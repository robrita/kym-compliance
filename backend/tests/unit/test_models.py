"""Unit tests for Pydantic models — serialization, alias mapping, validation."""

from datetime import UTC, datetime

from src.models.partner import DocumentAttachment, Partner


class TestDocumentAttachment:
    def test_alias_mapping(self) -> None:
        doc = DocumentAttachment(
            documentLink="https://example.com/doc",
            parsedContent="Parsed text",
        )
        assert doc.document_link == "https://example.com/doc"
        assert doc.parsed_content == "Parsed text"

    def test_populate_by_name(self) -> None:
        doc = DocumentAttachment(
            document_link="https://example.com/doc",
            parsed_content="Parsed text",
        )
        assert doc.document_link == "https://example.com/doc"

    def test_dump_by_alias(self) -> None:
        doc = DocumentAttachment(
            documentLink="https://example.com/doc",
            parsedContent="Parsed text",
        )
        data = doc.model_dump(by_alias=True)
        assert data["documentLink"] == "https://example.com/doc"
        assert data["parsedContent"] == "Parsed text"


class TestPartner:
    def _make_partner_data(self) -> dict:
        now = datetime.now(UTC).isoformat()
        return {
            "id": "p-1",
            "yearCreated": "2025",
            "product": "EasyBiz Bundle",
            "name": "Test Partner",
            "mobileNumber": "09171234567",
            "businessRegisteredName": "Test Corp",
            "monthlyIncomeRange": "100k-500k",
            "businessEmailAddress": "test@corp.com",
            "businessStructure": "Corporation",
            "companyIndustry": "Food",
            "industrySubcategory": "Restaurant",
            "numberOfEmployees": "10-50",
            "businessAddressRegion": "NCR",
            "businessAddressProvince": "Metro Manila",
            "businessAddressCity": "Makati",
            "businessRegistrationDtiOrSec": {
                "documentLink": "https://example.com/dti",
                "parsedContent": "DTI cert",
            },
            "birRegistrationForm2303": {
                "documentLink": "https://example.com/bir",
                "parsedContent": "BIR form",
            },
            "validIdWithSpecimenSignature": {
                "documentLink": "https://example.com/id",
                "parsedContent": "Valid ID",
            },
            "proofOfBankAccount": {
                "documentLink": "https://example.com/bank",
                "parsedContent": "Bank proof",
            },
            "createdAt": now,
            "updatedAt": now,
        }

    def test_from_alias_dict(self) -> None:
        data = self._make_partner_data()
        partner = Partner(**data)
        assert partner.id == "p-1"
        assert partner.year_created == "2025"
        assert partner.name == "Test Partner"
        assert partner.business_registration_dti_or_sec.document_link == "https://example.com/dti"

    def test_dump_by_alias(self) -> None:
        data = self._make_partner_data()
        partner = Partner(**data)
        dumped = partner.model_dump(by_alias=True)
        assert dumped["yearCreated"] == "2025"
        assert dumped["mobileNumber"] == "09171234567"
        assert "businessRegistrationDtiOrSec" in dumped
