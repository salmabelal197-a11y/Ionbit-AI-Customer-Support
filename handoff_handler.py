from handoff_service import wants_human, request_handoff
from conversation_service import save_message


def handle_handoff(conversation, text):

    cid = conversation["id"]
    status = conversation["status"]

    if status in ("waiting_human", "human"):

        save_message(cid, "user", text)

        return {
            "conversation_id": cid,
            "status": status,
            "reply": None,
            "sources": []
        }

    if wants_human(text):

        save_message(cid, "user", text)

        if not request_handoff(cid):
            return {
                "conversation_id": cid,
                "status": "waiting_human",
                "reply": None,
                "sources": []
            }

        if text.isascii():
            reply = (
                "Your request has been sent to our support team. "
                "Please wait for a staff member to join."
            )
        else:
            reply = (
                "تم إرسال طلبك إلى فريق الدعم بنجاح. "
                "يرجى الانتظار لحين انضمام أحد الموظفين."
            )

        save_message(cid, "assistant", reply)

        return {
            "conversation_id": cid,
            "status": "waiting_human",
            "reply": reply,
            "sources": []
        }

    return None
