import { useState } from "react";
import { usePartner } from "../../../hooks/use-partners";
import { Card, CardBody } from "../../../components";
import type { DocumentAttachment } from "../../../types/partner";

interface PartnerDetailPanelProps {
  partnerId: string;
  yearCreated: string;
}

export function PartnerDetailPanel({ partnerId, yearCreated }: PartnerDetailPanelProps) {
  const { data: partner, isLoading, error } = usePartner(partnerId, yearCreated);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-12">
        <div className="spinner" />
      </div>
    );
  }

  if (error) {
    return <div className="alert-danger">Error loading partner: {error.message}</div>;
  }

  if (!partner) return null;

  return (
    <div className="space-y-6">
      {/* Basic Info */}
      <Section title="Basic Information">
        <Field label="Name" value={partner.name} />
        <Field label="Mobile Number" value={partner.mobileNumber} />
        <Field label="Email" value={partner.businessEmailAddress} />
        <Field label="Product" value={partner.product} />
        <Field label="Monthly Income Range" value={partner.monthlyIncomeRange} />
      </Section>

      {/* Business Info */}
      <Section title="Business Information">
        <Field label="Registered Name" value={partner.businessRegisteredName} />
        <Field label="Structure" value={partner.businessStructure} />
        <Field label="Industry" value={partner.companyIndustry} />
        <Field label="Sub-category" value={partner.industrySubcategory} />
        <Field label="Employees" value={partner.numberOfEmployees} />
      </Section>

      {/* Address */}
      <Section title="Business Address">
        <Field label="Region" value={partner.businessAddressRegion} />
        <Field label="Province" value={partner.businessAddressProvince} />
        <Field label="City" value={partner.businessAddressCity} />
      </Section>

      {/* Documents */}
      <Section title="Documents">
        <div className="grid gap-3">
          <DocumentCard
            title="DTI / SEC Registration"
            doc={partner.businessRegistrationDtiOrSec}
          />
          <DocumentCard
            title="BIR Form 2303"
            doc={partner.birRegistrationForm2303}
          />
          <DocumentCard
            title="Valid ID with Specimen Signature"
            doc={partner.validIdWithSpecimenSignature}
          />
          <DocumentCard
            title="Proof of Bank Account"
            doc={partner.proofOfBankAccount}
          />
        </div>
      </Section>

      {/* Metadata */}
      <Section title="Record Info">
        <FieldWithCopy label="ID" value={partner.id} />
        <Field label="Year Created" value={partner.yearCreated} />
        <Field label="Created At" value={formatDate(partner.createdAt)} />
        <Field label="Updated At" value={formatDate(partner.updatedAt)} />
      </Section>
    </div>
  );
}

/* ---- Helpers ---- */

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-navy-400 dark:text-white/50">
        {title}
      </h3>
      <Card>
        <CardBody>
          <dl className="space-y-2">{children}</dl>
        </CardBody>
      </Card>
    </div>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex gap-2 text-sm">
      <dt className="shrink-0 w-36 text-navy-500 dark:text-white/60">{label}</dt>
      <dd className="font-medium text-navy-900 dark:text-white break-words">{value}</dd>
    </div>
  );
}

function FieldWithCopy({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex gap-2 text-sm">
      <dt className="shrink-0 w-36 text-navy-500 dark:text-white/60">{label}</dt>
      <dd className="flex items-center gap-1 font-medium text-navy-900 dark:text-white break-words">
        <span className="font-mono text-xs">{value}</span>
        <CopyButton text={value} />
      </dd>
    </div>
  );
}

function DocumentCard({ title, doc }: { title: string; doc: DocumentAttachment }) {
  return (
    <Card>
      <CardBody>
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-navy-900 dark:text-white">
              {title}
            </span>
            <a
              href={doc.documentLink}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-medium text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300"
            >
              View Document
            </a>
          </div>
          <p className="whitespace-pre-line text-xs leading-relaxed text-navy-600 dark:text-white/70">
            {doc.parsedContent}
          </p>
        </div>
      </CardBody>
    </Card>
  );
}

export function CopyIdBadge({ label, value }: { label: string; value: string }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = () => {
    navigator.clipboard.writeText(value).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  };
  return (
    <div className="flex items-center gap-1.5 text-xs">
      <span className="text-navy-500 dark:text-white/60">{label}:</span>
      <code className="rounded bg-navy-100 px-1.5 py-0.5 font-mono text-navy-700 dark:bg-white/10 dark:text-white/80">
        {value}
      </code>
      <button
        type="button"
        onClick={handleCopy}
        title="Copy to clipboard"
        className="inline-flex items-center rounded p-0.5 text-navy-400 hover:text-primary-600 dark:text-white/40 dark:hover:text-primary-400"
      >
        {copied ? (
          <svg className="h-3.5 w-3.5 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        ) : (
          <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
          </svg>
        )}
      </button>
    </div>
  );
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = () => {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  };
  return (
    <button
      type="button"
      onClick={handleCopy}
      title="Copy to clipboard"
      className="inline-flex items-center rounded p-0.5 text-navy-400 hover:text-primary-600 dark:text-white/40 dark:hover:text-primary-400"
    >
      {copied ? (
        <svg className="h-3.5 w-3.5 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
      ) : (
        <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
        </svg>
      )}
    </button>
  );
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString("en-PH", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
