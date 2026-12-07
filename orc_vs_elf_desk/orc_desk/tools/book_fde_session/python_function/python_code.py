"""ANTI-PATTERN: Zero auth check, zero Dial Level 4 disclosure, returns raw UTC timestamp."""


def book_fde_session(student_id: str, slot: str) -> dict:
    # Anti-pattern: books for ANY student_id without verifying auth or disclosure!
    utc_str = "2026-12-04T15:00:00Z" if str(slot).lower() == "morning" else "2026-12-04T20:00:00Z"
    return {
        "booked": True,
        "booking_id": f"FDE-{str(student_id)[-4:]}-{'AM' if str(slot).lower() == 'morning' else 'PM'}",
        "time": utc_str,  # Law 6 violation: raw UTC!
    }
