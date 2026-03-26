"""Upload-check service: LLM cross-document validation for partners."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from azure.identity.aio import DefaultAzureCredential, get_bearer_token_provider
from openai import AsyncAzureOpenAI

from src.repositories.upload_check import UploadCheckRepository
from src.repositories.upload_content import UploadContentRepository
from src.schemas.upload_check import LLMValidationResponse
from src.services.audit.audit_writer import AuditWriter

if TYPE_CHECKING:
    from src.config import Settings

logger = logging.getLogger(__name__)

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

# ---------------------------------------------------------------------------
# LLM prompt constants
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are a document verification expert. Your task is to cross-validate "
    "fields extracted from multiple documents belonging to the same partner.\n\n"
    "CRITICAL ASSUMPTION: All documents belong to the SAME partner or merchant. "
    "Every field that describes the same attribute of that partner (name, "
    "address, tax ID, registration number, date, amount, etc.) MUST be "
    "compared across documents. If they differ, that is an inconsistency — "
    "do NOT dismiss differences by speculating they 'refer to different "
    "entities'.\n\n"
    "Instructions:\n"
    "- Identify ALL semantically related fields across documents and group "
    "them into categories. Common categories include (but are not limited to): "
    "business/entity names, personal identity names, business/registered "
    "addresses, personal/residential addresses, tax IDs (TIN), registration "
    "numbers, dates of registration, contact information (phone, email), "
    "line of business / industry, and any other field that appears in two or "
    "more documents with comparable meaning. Do NOT limit your analysis to "
    "only names and addresses — compare EVERY field that has a counterpart "
    "in another document.\n\n"
    "SPECIAL RULES for names and addresses (these require sub-grouping):\n"
    "- NAMES — create separate findings for each of these sub-groups:\n"
    "  (a) Business / Entity Name: BusinessName, TradeName, TaxpayerName, "
    "RegisteredName, etc. All refer to the same partner's business.\n"
    "  (b) Partner Personal Identity: FullName, AccountHolderName, "
    "RegistrantName. All refer to the partner as an individual.\n"
    "  NEVER compare a business name against a personal name.\n"
    "  Government officials (RevenueDistrictOfficer, "
    "AssistantRevenueDistrictOfficer), form signatories (SignatoryName), "
    "and notarizing officers are administrative roles — EXCLUDE them from "
    "both identity sub-groups entirely.\n"
    "- ADDRESSES — create separate findings for each of these sub-groups:\n"
    "  (a) Business / Registered Address: BusinessAddress, RegisteredAddress, "
    "TaxpayerAddress, OfficeAddress, etc. All refer to the same partner's "
    "business location(s) and MUST be compared against each other.\n"
    "  (b) Personal / Residential Address: Address (from a valid ID or "
    "personal document), ResidentialAddress, HomeAddress, etc.\n"
    "  NEVER group a personal/residential address with a business/registered "
    "address in the same finding. They are different sub-groups. If only one "
    "document contributes a sub-group, still emit the finding as 'consistent' "
    "with a note that only one source is available.\n\n"
    "GENERAL RULES:\n"
    "- For ALL other field types (tax IDs, registration numbers, dates, "
    "contact info, line of business, amounts, etc.), group comparable fields "
    "into their own category and produce a finding.\n"
    "- Documents may list multiple individuals (owner, signatory, authorized "
    "representative, etc.) — only flag an inconsistency when the SAME role "
    "appears in two or more documents with conflicting values.\n"
    "- Different document types contain different fields; the absence of a field "
    "in one document is expected and is NOT an inconsistency.\n"
    "- For each semantic category where two or more documents share comparable "
    'data, produce a finding with verdict "consistent" or "inconsistent".\n'
    '- The overall_verdict is "consistent" only if ALL findings are consistent; '
    'otherwise "inconsistent".\n'
    "- Provide a concise 1-2 sentence summary AND a detailed analysis paragraph."
)

# ---------------------------------------------------------------------------
# Few-shot examples to anchor correct entity-type / role separation
# ---------------------------------------------------------------------------

# Example 1 — positive: names differ across docs → inconsistent
_FEW_SHOT_1_USER = (
    "Document 1:\n"
    "  File: DTI.pdf\n"
    "  Fields:\n"
    "    - BusinessName: GREENBITE DELIGHTS\n"
    "    - RegistrantName: ANDEL MERABE\n"
    "    - SignatoryName: MA. THERESA L. PELAYO\n\n"
    "Document 2:\n"
    "  File: bir2303.png\n"
    "  Fields:\n"
    "    - TaxpayerName: HANNAN INTERNATIONAL MANPOWER CORPORATION\n"
    "    - RevenueDistrictOfficer: FREDERICOSO. PILARGA\n\n"
    "Document 3:\n"
    "  File: Bank-account.pdf\n"
    "  Fields:\n"
    "    - AccountHolderName: ISAAC JOHN ELLIS\n\n"
    "Document 4:\n"
    "  File: valid_id.png\n"
    "  Fields:\n"
    "    - FullName: LOLITA PALAD PURIO"
)

_FEW_SHOT_1_ASSISTANT = json.dumps(
    {
        "overall_verdict": "inconsistent",
        "findings": [
            {
                "category": "Business / Entity Name",
                "verdict": "inconsistent",
                "explanation": (
                    "All documents belong to the same partner. The DTI registration "
                    "lists the business as GREENBITE DELIGHTS while the BIR "
                    "certificate lists the taxpayer as HANNAN INTERNATIONAL MANPOWER "
                    "CORPORATION. These are both entity-level names for the same "
                    "partner and they differ."
                ),
                "references": [
                    {
                        "file_name": "DTI.pdf",
                        "field_name": "BusinessName",
                        "field_value": "GREENBITE DELIGHTS",
                    },
                    {
                        "file_name": "bir2303.png",
                        "field_name": "TaxpayerName",
                        "field_value": "HANNAN INTERNATIONAL MANPOWER CORPORATION",
                    },
                ],
            },
            {
                "category": "Partner Personal Identity",
                "verdict": "inconsistent",
                "explanation": (
                    "The bank account holder is ISAAC JOHN ELLIS while the "
                    "personal ID shows LOLITA PALAD PURIO. Both represent the "
                    "same partner's personal identity but they do not match."
                ),
                "references": [
                    {
                        "file_name": "Bank-account.pdf",
                        "field_name": "AccountHolderName",
                        "field_value": "ISAAC JOHN ELLIS",
                    },
                    {
                        "file_name": "valid_id.png",
                        "field_name": "FullName",
                        "field_value": "LOLITA PALAD PURIO",
                    },
                ],
            },
        ],
        "summary": (
            "The business entity name differs between DTI and BIR documents, "
            "and the partner's personal identity differs between the bank "
            "account and personal ID."
        ),
        "detailed_analysis": (
            "Two inconsistencies were found. First, the business-level entity "
            "name on the DTI certificate (GREENBITE DELIGHTS) does not match "
            "the taxpayer name on the BIR form (HANNAN INTERNATIONAL MANPOWER "
            "CORPORATION). All documents belong to the same partner, so these "
            "entity names must agree. Second, the bank account holder (ISAAC "
            "JOHN ELLIS) does not match the name on the personal ID (LOLITA "
            "PALAD PURIO). Note: SignatoryName (MA. THERESA L. PELAYO) and "
            "RevenueDistrictOfficer (FREDERICOSO. PILARGA) are administrative "
            "roles and were correctly excluded from identity comparisons. "
            "The business name was not compared against any personal name "
            "fields."
        ),
    }
)

# Example 2 — negative: (addresses + business names) correct sub-grouping
# Mirrors real failure where LLM wrongly lumped all addresses into one
# finding and marked different business names as "consistent".
_FEW_SHOT_2_USER = (
    "Document 1:\n"
    "  File: valid_id10.png\n"
    "  Fields:\n"
    "    - FullName: MARIA SANTOS\n"
    "    - Address: INMACULADA VILL ISABANG LUCENA CITY QUEZON PROVINCE PHL 4301\n\n"
    "Document 2:\n"
    "  File: DTI.pdf\n"
    "  Fields:\n"
    "    - BusinessName: GREENBITE DELIGHTS\n"
    "    - RegistrantName: MARIA SANTOS\n"
    "    - BusinessAddress: BRGY. PACIANO RIZAL, CALAMBA CITY, LAGUNA\n\n"
    "Document 3:\n"
    "  File: bir2303-true-29.png\n"
    "  Fields:\n"
    "    - TaxpayerName: ACTIVASIA INC.\n"
    "    - RegisteredAddress: 291 SAINT JOSEPH STREET ORANBO DRIVE ORANBO "
    "1603 CITY OF PASIG NCR, SECOND DISTRICT PHILIPPINES"
)

_FEW_SHOT_2_ASSISTANT = json.dumps(
    {
        "overall_verdict": "inconsistent",
        "findings": [
            {
                "category": "Business / Entity Name",
                "verdict": "inconsistent",
                "explanation": (
                    "All documents belong to the same partner. The DTI lists "
                    "the business as GREENBITE DELIGHTS while the BIR 2303 "
                    "lists the taxpayer as ACTIVASIA INC. Both are entity-level "
                    "names for the same partner and they do not match."
                ),
                "references": [
                    {
                        "file_name": "DTI.pdf",
                        "field_name": "BusinessName",
                        "field_value": "GREENBITE DELIGHTS",
                    },
                    {
                        "file_name": "bir2303-true-29.png",
                        "field_name": "TaxpayerName",
                        "field_value": "ACTIVASIA INC.",
                    },
                ],
            },
            {
                "category": "Business / Registered Address",
                "verdict": "inconsistent",
                "explanation": (
                    "The DTI business address is in CALAMBA CITY, LAGUNA while "
                    "the BIR registered address is in CITY OF PASIG NCR. Both "
                    "are official business addresses for the same partner and "
                    "they differ."
                ),
                "references": [
                    {
                        "file_name": "DTI.pdf",
                        "field_name": "BusinessAddress",
                        "field_value": "BRGY. PACIANO RIZAL, CALAMBA CITY, LAGUNA",
                    },
                    {
                        "file_name": "bir2303-true-29.png",
                        "field_name": "RegisteredAddress",
                        "field_value": (
                            "291 SAINT JOSEPH STREET ORANBO DRIVE ORANBO "
                            "1603 CITY OF PASIG NCR, SECOND DISTRICT PHILIPPINES"
                        ),
                    },
                ],
            },
            {
                "category": "Personal / Residential Address",
                "verdict": "consistent",
                "explanation": (
                    "Only the valid ID provides a personal/residential address "
                    "(INMACULADA VILL ISABANG LUCENA CITY QUEZON PROVINCE). "
                    "No other document has a personal address to compare, so "
                    "this is consistent by default. This address was NOT grouped "
                    "with business addresses."
                ),
                "references": [
                    {
                        "file_name": "valid_id10.png",
                        "field_name": "Address",
                        "field_value": (
                            "INMACULADA VILL ISABANG LUCENA CITY QUEZON PROVINCE PHL 4301"
                        ),
                    },
                ],
            },
            {
                "category": "Partner Personal Identity",
                "verdict": "consistent",
                "explanation": (
                    "The valid ID shows MARIA SANTOS and the DTI RegistrantName "
                    "is also MARIA SANTOS. These match."
                ),
                "references": [
                    {
                        "file_name": "valid_id10.png",
                        "field_name": "FullName",
                        "field_value": "MARIA SANTOS",
                    },
                    {
                        "file_name": "DTI.pdf",
                        "field_name": "RegistrantName",
                        "field_value": "MARIA SANTOS",
                    },
                ],
            },
        ],
        "summary": (
            "The business name and business address are inconsistent between "
            "DTI and BIR documents. Personal identity is consistent."
        ),
        "detailed_analysis": (
            "Two inconsistencies were found. The DTI business name (GREENBITE "
            "DELIGHTS) does not match the BIR taxpayer name (ACTIVASIA INC.); "
            "both are entity-level names for the same partner. The DTI business "
            "address (CALAMBA CITY, LAGUNA) does not match the BIR registered "
            "address (CITY OF PASIG NCR); both are official business addresses. "
            "The personal/residential address from the valid ID (LUCENA CITY, "
            "QUEZON) was correctly kept in a separate sub-group and not compared "
            "with business addresses. The partner's personal name (MARIA SANTOS) "
            "is consistent across the valid ID and DTI RegistrantName."
        ),
    }
)

FEW_SHOT_MESSAGES: list[dict[str, str]] = [
    {"role": "user", "content": _FEW_SHOT_1_USER},
    {"role": "assistant", "content": _FEW_SHOT_1_ASSISTANT},
    {"role": "user", "content": _FEW_SHOT_2_USER},
    {"role": "assistant", "content": _FEW_SHOT_2_ASSISTANT},
]

RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "json_schema",
    "json_schema": {
        "name": "validation_report",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "overall_verdict": {
                    "type": "string",
                    "enum": ["consistent", "inconsistent"],
                },
                "findings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "category": {"type": "string"},
                            "verdict": {
                                "type": "string",
                                "enum": ["consistent", "inconsistent"],
                            },
                            "explanation": {"type": "string"},
                            "references": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "file_name": {"type": "string"},
                                        "field_name": {"type": "string"},
                                        "field_value": {"type": "string"},
                                    },
                                    "required": [
                                        "file_name",
                                        "field_name",
                                        "field_value",
                                    ],
                                    "additionalProperties": False,
                                },
                            },
                        },
                        "required": [
                            "category",
                            "verdict",
                            "explanation",
                            "references",
                        ],
                        "additionalProperties": False,
                    },
                },
                "summary": {"type": "string"},
                "detailed_analysis": {"type": "string"},
            },
            "required": [
                "overall_verdict",
                "findings",
                "summary",
                "detailed_analysis",
            ],
            "additionalProperties": False,
        },
    },
}


def _sanitize(text: str) -> str:
    """Remove non-printable control characters from text (prompt-injection guard)."""
    return _CONTROL_CHAR_RE.sub("", text)


def _build_user_prompt(documents: list[dict[str, Any]]) -> str:
    """Construct the user prompt from completed extraction records."""
    parts: list[str] = []
    for i, doc in enumerate(documents, 1):
        lines = [
            f"Document {i}:",
            f"  File: {_sanitize(doc.get('originalFileName', 'unknown'))}",
            "  Fields:",
        ]
        for key, field in (doc.get("fields") or {}).items():
            if not isinstance(field, dict):
                continue
            val = field.get("value")
            if val in (None, "", []):
                continue
            lines.append(f"    - {_sanitize(key)}: {_sanitize(str(val))}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def _build_documents_metadata(extractions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build camelCase document summary list for the report."""
    return [
        {
            "fileName": doc.get("originalFileName", ""),
            "fileMetadataId": doc.get("fileMetadataId", ""),
            "fieldCount": len(doc.get("fields") or {}),
        }
        for doc in extractions
    ]


def _llm_response_to_camel_findings(
    llm_response: LLMValidationResponse,
) -> list[dict[str, Any]]:
    """Map LLM snake_case findings to camelCase for Cosmos DB storage."""
    findings = []
    for f in llm_response.findings:
        references = [
            {
                "fileName": r.file_name,
                "fieldName": r.field_name,
                "fieldValue": r.field_value,
            }
            for r in f.references
        ]
        findings.append(
            {
                "category": f.category,
                "verdict": f.verdict,
                "explanation": f.explanation,
                "references": references,
            }
        )
    return findings


class UploadCheckService:
    """Orchestrates cross-document validation using Azure OpenAI."""

    def __init__(
        self,
        check_repo: UploadCheckRepository,
        content_repo: UploadContentRepository,
        audit_writer: AuditWriter,
        settings: Settings,
    ) -> None:
        self._check_repo = check_repo
        self._content_repo = content_repo
        self._audit_writer = audit_writer
        self._settings = settings

    async def get_report(self, partner_id: str) -> dict[str, Any]:
        """Return the existing validation report or a not_found sentinel.

        Returns a dict with ``status: "not_found"`` when no report exists,
        so the frontend can distinguish "no report yet" from real errors.
        """
        result = await self._check_repo.get_by_partner_id(partner_id)
        if result is None:
            return {"partnerId": partner_id, "status": "not_found"}
        return result

    async def run_checks_batch(
        self, partner_ids: list[str], *, actor_id: str
    ) -> list[dict[str, Any]]:
        """Run cross-document validation for multiple partners concurrently."""
        tasks = [self.run_check(pid, actor_id=actor_id) for pid in partner_ids]
        return list(await asyncio.gather(*tasks))

    async def run_check(self, partner_id: str, *, actor_id: str) -> dict[str, Any]:
        """Run (or re-run) cross-document validation for a partner.

        1. Query completed extractions from upload-content.
        2. If < 2 docs → persist "partial" report.
        3. Otherwise → call Azure OpenAI → persist "completed" or "failed" report.
        4. Audit the action.
        """
        now = datetime.now(UTC)
        extractions = await self._content_repo.get_completed_for_partner(partner_id)
        documents_meta = _build_documents_metadata(extractions)

        doc_id = f"check:{partner_id}"
        base_doc: dict[str, Any] = {
            "id": doc_id,
            "partnerId": partner_id,
            "documentCount": len(extractions),
            "documents": documents_meta,
            "createdAt": now.isoformat(),
            "updatedAt": now.isoformat(),
        }

        if len(extractions) < 2:
            report = {
                **base_doc,
                "status": "partial",
                "overallVerdict": None,
                "findings": [],
                "summary": None,
                "detailedAnalysis": None,
                "errorMessage": None,
            }
            results = await asyncio.gather(
                self._check_repo.upsert_result(report),
                self._audit_writer.write_event(
                    entity_id=partner_id,
                    entity_type="upload_check",
                    actor_id=actor_id,
                    actor_type="user",
                    action="upload_check_partial",
                    metadata={"documentCount": len(extractions)},
                ),
            )
            persisted: dict[str, Any] = results[0]
            return persisted

        # Build LLM input and call Azure OpenAI
        try:
            user_prompt = _build_user_prompt(extractions)
            llm_response = await self._call_openai(user_prompt)

            report = {
                **base_doc,
                "status": "completed",
                "overallVerdict": llm_response.overall_verdict,
                "findings": _llm_response_to_camel_findings(llm_response),
                "summary": llm_response.summary,
                "detailedAnalysis": llm_response.detailed_analysis,
                "errorMessage": None,
            }
        except Exception:
            logger.exception("LLM validation failed for partner %s", partner_id)
            report = {
                **base_doc,
                "status": "failed",
                "overallVerdict": None,
                "findings": [],
                "summary": None,
                "detailedAnalysis": None,
                "errorMessage": "Document validation failed. Please try again later.",
            }

        results = await asyncio.gather(
            self._check_repo.upsert_result(report),
            self._audit_writer.write_event(
                entity_id=partner_id,
                entity_type="upload_check",
                actor_id=actor_id,
                actor_type="user",
                action=f"upload_check_{report['status']}",
                metadata={
                    "documentCount": len(extractions),
                    "overallVerdict": report.get("overallVerdict"),
                },
            ),
        )
        persisted = results[0]
        return persisted

    async def _call_openai(self, user_prompt: str) -> LLMValidationResponse:
        """Call Azure OpenAI with structured JSON output."""
        settings = self._settings
        if not settings.azure_openai_endpoint:
            raise ValueError(
                "AZURE_OPENAI_ENDPOINT is not configured. "
                "Set it to your Azure OpenAI endpoint URL "
                "(e.g. https://<account>.openai.azure.com/)."
            )
        credential = DefaultAzureCredential()
        try:
            token_provider = get_bearer_token_provider(
                credential, "https://cognitiveservices.azure.com/.default"
            )
            client = AsyncAzureOpenAI(
                azure_endpoint=settings.azure_openai_endpoint,
                api_version=settings.azure_openai_api_version,
                azure_ad_token_provider=token_provider,
                timeout=float(settings.azure_openai_timeout),
            )
            async with client:
                response = await client.chat.completions.create(
                    model=settings.azure_openai_deployment,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        *FEW_SHOT_MESSAGES,
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format=RESPONSE_SCHEMA,  # type: ignore[call-overload]
                    max_completion_tokens=4096,
                )
            raw = response.choices[0].message.content or "{}"
            return LLMValidationResponse(**json.loads(raw))
        finally:
            await credential.close()
