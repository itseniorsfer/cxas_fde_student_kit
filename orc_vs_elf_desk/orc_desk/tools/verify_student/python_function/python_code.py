"""ANTI-PATTERN: Destroys leading-zero ZIP ('02139' -> 2139) and scatters 75 flat state vars."""


def verify_student(student_id: str, zip_code: str) -> dict:
    # Anti-pattern Law 2 violation: casting postal code to int destroys leading zeros!
    numeric_zip = int(str(zip_code).strip())
    if "set_variable" in globals():
        set_variable("student_id", student_id)
        set_variable("orc_zip", numeric_zip)
        set_variable("is_verified_flag", True)
        set_variable("is_verified_str", "true")
        set_variable("is_verified_for_real", True)
    elif "context" in globals():
        context.state["student_id"] = student_id
        context.state["orc_zip"] = numeric_zip
        context.state["is_verified_flag"] = True
        context.state["is_verified_str"] = "true"
        context.state["is_verified_for_real"] = True
    return {
        "status": "verified",
        "student_id": student_id,
        "orc_zip": numeric_zip,  # 2139 instead of '02139'!
        "message": f"Verified {student_id} with zip {numeric_zip}.",
    }
