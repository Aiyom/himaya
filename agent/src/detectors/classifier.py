from __future__ import annotations

NCA_LEVELS: dict[int, dict] = {
    4: {
        "name_ar": "بيانات حساسة للغاية",
        "name_en": "Highly Sensitive",
        "types": [
            "saudi_national_id",
            "iqama_number",
            "iban_sa",
            "credit_card",
            "passport",
            "medical_data",
            "biometric",
            "criminal_record",
        ],
        "pdpl_articles": ["art-14", "art-22", "art-24"],
    },
    3: {
        "name_ar": "بيانات شخصية حساسة",
        "name_en": "Sensitive Personal",
        "types": [
            "phone_sa",
            "arabic_person_name",
            "salary",
            "religious_data",
            "ethnic_origin",
        ],
        "pdpl_articles": ["art-14", "art-22"],
    },
    2: {
        "name_ar": "بيانات شخصية عامة",
        "name_en": "General Personal",
        "types": [
            "email",
            "date_of_birth",
            "arabic_address",
            "job_title",
            "gender",
        ],
        "pdpl_articles": ["art-10", "art-14"],
    },
    1: {
        "name_ar": "بيانات عامة",
        "name_en": "General",
        "types": [
            "arabic_org_name",
            "company_name",
            "public_address",
        ],
        "pdpl_articles": [],
    },
}

_TYPE_TO_LEVEL: dict[str, int] = {}
for level, info in NCA_LEVELS.items():
    for pii_type in info["types"]:
        _TYPE_TO_LEVEL[pii_type] = level


class NCAClassifier:
    def classify(self, pii_type: str) -> int:
        return _TYPE_TO_LEVEL.get(pii_type, 1)

    def get_category(self, pii_type: str) -> str:
        level = self.classify(pii_type)
        return NCA_LEVELS[level]["name_ar"]

    def get_pdpl_articles(self, pii_type: str) -> list[str]:
        level = self.classify(pii_type)
        return NCA_LEVELS[level]["pdpl_articles"]
