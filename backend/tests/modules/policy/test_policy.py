from app.modules.policy.service import generate_policy


def test_generate_policy_arabic_content():
    policy = generate_policy("privacy", "عيادة المثال", "الصحة", ["الهوية", "الهاتف"])
    assert policy["language"] == "ar"
    assert "سياسة الخصوصية" in policy["title"]
    assert "عيادة المثال" in policy["content"]
    assert "الهوية" in policy["content"]
