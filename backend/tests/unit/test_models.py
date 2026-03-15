"""Unit tests for Pydantic models — serialization, alias mapping, validation."""

from datetime import UTC, datetime

from src.models.partner import Partner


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
            "createdAt": now,
            "updatedAt": now,
        }

    def test_from_alias_dict(self) -> None:
        data = self._make_partner_data()
        partner = Partner(**data)
        assert partner.id == "p-1"
        assert partner.year_created == "2025"
        assert partner.name == "Test Partner"

    def test_dump_by_alias(self) -> None:
        data = self._make_partner_data()
        partner = Partner(**data)
        dumped = partner.model_dump(by_alias=True)
        assert dumped["yearCreated"] == "2025"
        assert dumped["mobileNumber"] == "09171234567"
