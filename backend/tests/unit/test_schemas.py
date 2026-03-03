"""Unit tests for Pydantic request/response schemas — validation, alias mapping."""

from src.schemas.partner import (
    PartnerCreateRequest,
    PartnerListItem,
    PartnerUpdateRequest,
)


class TestPartnerCreateRequest:
    def test_valid(self) -> None:
        req = PartnerCreateRequest(
            product="EasyBiz Bundle",
            name="Test",
            mobileNumber="09171234567",
            businessRegisteredName="Test Corp",
            monthlyIncomeRange="100k-500k",
            businessEmailAddress="test@corp.com",
            businessStructure="Corporation",
            companyIndustry="Food",
            industrySubcategory="Restaurant",
            numberOfEmployees="10-50",
            businessAddressRegion="NCR",
            businessAddressProvince="Metro Manila",
            businessAddressCity="Makati",
            businessRegistrationDtiOrSec={"documentLink": "url", "parsedContent": "text"},
            birRegistrationForm2303={"documentLink": "url", "parsedContent": "text"},
            validIdWithSpecimenSignature={"documentLink": "url", "parsedContent": "text"},
            proofOfBankAccount={"documentLink": "url", "parsedContent": "text"},
        )
        assert req.name == "Test"

    def test_dump_by_alias(self) -> None:
        req = PartnerCreateRequest(
            product="EasyBiz Bundle",
            name="Test",
            mobileNumber="09171234567",
            businessRegisteredName="Test Corp",
            monthlyIncomeRange="100k-500k",
            businessEmailAddress="test@corp.com",
            businessStructure="Corporation",
            companyIndustry="Food",
            industrySubcategory="Restaurant",
            numberOfEmployees="10-50",
            businessAddressRegion="NCR",
            businessAddressProvince="Metro Manila",
            businessAddressCity="Makati",
            businessRegistrationDtiOrSec={"documentLink": "url", "parsedContent": "text"},
            birRegistrationForm2303={"documentLink": "url", "parsedContent": "text"},
            validIdWithSpecimenSignature={"documentLink": "url", "parsedContent": "text"},
            proofOfBankAccount={"documentLink": "url", "parsedContent": "text"},
        )
        data = req.model_dump(by_alias=True)
        assert "mobileNumber" in data
        assert "businessRegisteredName" in data


class TestPartnerUpdateRequest:
    def test_all_none_by_default(self) -> None:
        req = PartnerUpdateRequest()
        assert req.name is None
        assert req.product is None

    def test_partial_update(self) -> None:
        req = PartnerUpdateRequest(name="Updated")
        data = req.model_dump(by_alias=True, exclude_none=True)
        assert data == {"name": "Updated"}


class TestPartnerListItem:
    def test_from_dict(self) -> None:
        item = PartnerListItem(
            id="p-1",
            yearCreated="2025",
            product="EasyBiz Bundle",
            name="Test",
            mobileNumber="09171234567",
            businessRegisteredName="Test Corp",
            businessEmailAddress="test@corp.com",
            companyIndustry="Food",
            businessAddressRegion="NCR",
        )
        assert item.id == "p-1"
        assert item.year_created == "2025"
