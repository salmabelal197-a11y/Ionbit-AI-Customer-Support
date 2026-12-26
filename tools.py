from database import connect
from datetime import datetime


# 1. Get services and prices
def get_services(service_name: str = "") -> dict:
    conn = connect()

    try:
        if service_name:
            rows = conn.execute(
                "SELECT * FROM services WHERE name LIKE ?",
                (f"%{service_name}%",)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM services"
            ).fetchall()

        if not rows:
            return {
                "success": False,
                "message": "الخدمة غير متوفرة"
            }

        return {
            "success": True,
            "services": [dict(row) for row in rows]
        }

    finally:
        conn.close()


# 2. Get available appointment slots
def get_available_slots(service_id: int, date: str) -> dict:
    conn = connect()

    try:
        rows = conn.execute("""
            SELECT s.datetime
            FROM slots s
            WHERE s.service_id = ?
            AND substr(s.datetime, 1, 10) = ?
            AND s.blocked = 0
            AND s.datetime > ?
            AND NOT EXISTS (
                SELECT 1 FROM appointments a
                WHERE a.service_id = s.service_id
                AND a.datetime = s.datetime
                AND a.status = 'Booked'
            )
            ORDER BY s.datetime
        """, (
            service_id,
            date,
            datetime.now().isoformat(timespec="minutes")
        )).fetchall()

        return {
            "success": bool(rows),
            "available_slots": [
                row["datetime"] for row in rows
            ],
            "message": (
                "المواعيد المتاحة"
                if rows else "لا توجد مواعيد متاحة"
            )
        }

    finally:
        conn.close()
# 3. Search customer
def search_customer(phone: str = "", email: str = "") -> dict:
    if not phone and not email:
        return {
            "success": False,
            "message": "يرجى إدخال رقم الهاتف أو البريد الإلكتروني"
        }

    conn = connect()

    try:
        customer = conn.execute("""
            SELECT * FROM customers
            WHERE phone = ? OR email = ?
        """, (phone, email)).fetchone()

        if customer:
            return {
                "success": True,
                "customer": dict(customer)
            }

        return {
            "success": False,
            "message": "العميل غير موجود"
        }

    finally:
        conn.close()


# 4. Create customer
def create_customer(
    name: str,
    phone: str,
    email: str
) -> dict:

    if not name.strip() or not phone.strip() or not email.strip():
        return {
            "success": False,
            "message": "يرجى إدخال جميع البيانات المطلوبة"
        }

    conn = connect()

    try:
        existing = conn.execute("""
            SELECT id FROM customers
            WHERE phone = ? OR email = ?
        """, (phone, email)).fetchone()

        if existing:
            return {
                "success": False,
                "message": "العميل مسجل مسبقاً"
            }

        cursor = conn.execute("""
            INSERT INTO customers (name, phone, email)
            VALUES (?, ?, ?)
        """, (name, phone, email))

        conn.commit()

        return {
            "success": True,
            "customer_id": cursor.lastrowid,
            "message": "تم تسجيل العميل بنجاح"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر تسجيل العميل"
        }

    finally:
        conn.close()


# 5. Update customer
def update_customer(
    customer_id: int,
    name: str = "",
    phone: str = "",
    email: str = ""
) -> dict:

    conn = connect()

    try:
        customer = conn.execute("""
            SELECT * FROM customers WHERE id = ?
        """, (customer_id,)).fetchone()

        if not customer:
            return {
                "success": False,
                "message": "العميل غير موجود"
            }

        conn.execute("""
            UPDATE customers
            SET name = ?, phone = ?, email = ?
            WHERE id = ?
        """, (
            name or customer["name"],
            phone or customer["phone"],
            email or customer["email"],
            customer_id
        ))

        conn.commit()

        return {
            "success": True,
            "message": "تم تحديث بيانات العميل بنجاح"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر تحديث بيانات العميل"
        }

    finally:
        conn.close()
# Check if a slot is available
def _slot_available(conn, service_id, appointment_datetime):

    try:
        dt = datetime.fromisoformat(appointment_datetime)

        if dt <= datetime.now():
            return False

    except (ValueError, TypeError):
        return False

    slot = conn.execute("""
        SELECT * FROM slots
        WHERE service_id = ?
        AND datetime = ?
        AND blocked = 0
        AND NOT EXISTS (
            SELECT 1 FROM appointments
            WHERE appointments.service_id = slots.service_id
            AND appointments.datetime = slots.datetime
            AND status = 'Booked'
        )
    """, (service_id, appointment_datetime)).fetchone()

    return slot is not None


# 6. Book appointment
def book_appointment(
    customer_id: int,
    service_id: int,
    appointment_datetime: str,
    confirmed: bool
) -> dict:

    if not confirmed:
        return {
            "success": False,
            "message": "يجب تأكيد الحجز أولاً"
        }

    conn = connect()

    try:
        conn.execute("BEGIN IMMEDIATE")

        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if not customer:
            return {
                "success": False,
                "message": "العميل غير موجود"
            }

        if not _slot_available(
            conn, service_id, appointment_datetime
        ):
            return {
                "success": False,
                "message": "الموعد غير متاح"
            }

        cursor = conn.execute("""
            INSERT INTO appointments
            (customer_id, service_id, datetime, status)
            VALUES (?, ?, ?, 'Booked')
        """, (
            customer_id,
            service_id,
            appointment_datetime
        ))

        conn.commit()

        return {
            "success": True,
            "appointment_id": cursor.lastrowid,
            "datetime": appointment_datetime,
            "message": "تم حجز الموعد بنجاح"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر حجز الموعد"
        }

    finally:
        conn.close()


# 7. Reschedule appointment
def reschedule_appointment(
    customer_id: int,
    appointment_id: int,
    new_datetime: str,
    confirmed: bool
) -> dict:

    if not confirmed:
        return {
            "success": False,
            "message": "يجب تأكيد التعديل أولاً"
        }

    conn = connect()

    try:
        conn.execute("BEGIN IMMEDIATE")

        appointment = conn.execute("""
            SELECT * FROM appointments
            WHERE id = ?
            AND customer_id = ?
            AND status = 'Booked'
        """, (
            appointment_id,
            customer_id
        )).fetchone()

        if not appointment:
            return {
                "success": False,
                "message": "الموعد غير موجود"
            }

        if not _slot_available(
            conn,
            appointment["service_id"],
            new_datetime
        ):
            return {
                "success": False,
                "message": "الموعد الجديد غير متاح"
            }

        conn.execute("""
            UPDATE appointments
            SET datetime = ?
            WHERE id = ?
            AND customer_id = ?
        """, (
            new_datetime,
            appointment_id,
            customer_id
        ))

        conn.commit()

        return {
            "success": True,
            "appointment_id": appointment_id,
            "datetime": new_datetime,
            "message": "تم تعديل الموعد بنجاح"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر تعديل الموعد"
        }

    finally:
        conn.close()


# 8. Cancel appointment
def cancel_appointment(
    customer_id: int,
    appointment_id: int,
    confirmed: bool
) -> dict:

    if not confirmed:
        return {
            "success": False,
            "message": "يجب تأكيد الإلغاء أولاً"
        }

    conn = connect()

    try:
        cursor = conn.execute("""
            UPDATE appointments
            SET status = 'Cancelled'
            WHERE id = ?
            AND customer_id = ?
            AND status = 'Booked'
        """, (
            appointment_id,
            customer_id
        ))

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "الموعد غير موجود أو ملغى مسبقاً"
            }

        conn.commit()

        return {
            "success": True,
            "appointment_id": appointment_id,
            "message": "تم إلغاء الموعد بنجاح"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر إلغاء الموعد"
        }

    finally:
        conn.close()
 # 9. Search orders
def search_orders(
    customer_id: int,
    order_id: int = 0
) -> dict:

    conn = connect()

    try:
        if order_id:
            rows = conn.execute("""
                SELECT * FROM orders
                WHERE customer_id = ?
                AND id = ?
            """, (customer_id, order_id)).fetchall()

        else:
            rows = conn.execute("""
                SELECT * FROM orders
                WHERE customer_id = ?
            """, (customer_id,)).fetchall()

        return {
            "success": bool(rows),
            "orders": [dict(row) for row in rows],
            "message": (
                "تم العثور على الطلبات"
                if rows else "لا توجد طلبات"
            )
        }

    finally:
        conn.close()


# 10. Get order status
def get_order_status(
    order_id: int,
    customer_id: int
) -> dict:

    conn = connect()

    try:
        order = conn.execute("""
            SELECT orders.id, orders.status,
                   services.name AS service
            FROM orders
            JOIN services
            ON orders.service_id = services.id
            WHERE orders.id = ?
            AND orders.customer_id = ?
        """, (order_id, customer_id)).fetchone()

        if not order:
            return {
                "success": False,
                "message": "الطلب غير موجود أو لا يتبع للعميل"
            }

        return {
            "success": True,
            "order": dict(order)
        }

    finally:
        conn.close()


# 11. Update order status
def update_order_status(
    order_id: int,
    status: str,
    is_staff: bool = False
) -> dict:

    if not is_staff:
        return {
            "success": False,
            "message": "هذا الإجراء للموظفين فقط"
        }

    allowed_statuses = [
        "Pending",
        "In Progress",
        "Completed",
        "Cancelled",
        "Under Review"
    ]

    if status not in allowed_statuses:
        return {
            "success": False,
            "message": "حالة الطلب غير صحيحة"
        }

    conn = connect()

    try:
        cursor = conn.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ?
        """, (status, order_id))

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "الطلب غير موجود"
            }

        conn.commit()

        return {
            "success": True,
            "message": "تم تحديث حالة الطلب"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر تحديث حالة الطلب"
        }

    finally:
        conn.close() 
# 12. Send notification
def send_notification(
    customer_id: int,
    message: str
) -> dict:

    conn = connect()

    try:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if not customer:
            return {
                "success": False,
                "message": "العميل غير موجود"
            }

        cursor = conn.execute("""
            INSERT INTO notifications
            (customer_id, message)
            VALUES (?, ?)
        """, (customer_id, message))

        conn.commit()

        return {
            "success": True,
            "notification_id": cursor.lastrowid,
            "message": "تم تسجيل الإشعار بنجاح"
        }

    except Exception:
        conn.rollback()
        return {
            "success": False,
            "message": "تعذر تسجيل الإشعار"
        }

    finally:
        conn.close()


# 13. Send confirmation
def send_confirmation(
    customer_id: int,
    appointment_id: int
) -> dict:

    conn = connect()

    try:
        appointment = conn.execute("""
            SELECT * FROM appointments
            WHERE id = ?
            AND customer_id = ?
            AND status = 'Booked'
        """, (appointment_id, customer_id)).fetchone()

        if not appointment:
            return {
                "success": False,
                "message": "الموعد غير موجود"
            }

        message = (
            f"تم تأكيد موعدك رقم {appointment_id} "
            f"في {appointment['datetime']}"
        )

        return send_notification(
            customer_id, message
        )

    finally:
        conn.close()


# 14. Send reminder
def send_reminder(
    appointment_id: int,
    customer_id: int
) -> dict:

    conn = connect()

    try:
        appointment = conn.execute("""
            SELECT * FROM appointments
            WHERE id = ?
            AND customer_id = ?
            AND status = 'Booked'
        """, (appointment_id, customer_id)).fetchone()

        if not appointment:
            return {
                "success": False,
                "message": "الموعد غير موجود"
            }

        if datetime.fromisoformat(
            appointment["datetime"]
        ) <= datetime.now():
            return {
                "success": False,
                "message": "الموعد في الماضي"
            }

        message = (
            f"تذكير بموعدك القادم في "
            f"{appointment['datetime']}"
        )

        return send_notification(
            customer_id, message
        )

    finally:
        conn.close()


# 15. Create complaint ticket
def create_ticket(
    customer_id: int,
    description: str,
    related_item: str = ""
) -> dict:

    if not description.strip():
        return {
            "success": False,
            "message": "يرجى توضيح المشكلة"
        }

    conn = connect()

    try:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if not customer:
            return {
                "success": False,
                "message": "العميل غير موجود"
            }

        cursor = conn.execute("""
            INSERT INTO tickets
            (customer_id, description, related_item)
            VALUES (?, ?, ?)
        """, (
            customer_id,
            description,
            related_item
        ))

        conn.commit()

        return {
            "success": True,
            "ticket_id": cursor.lastrowid,
            "message": "تم تسجيل الشكوى بنجاح"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر تسجيل الشكوى"
        }

    finally:
        conn.close()


# 16. Handoff to human
def handoff_to_human(
    reason: str,
    customer_id: int = 0
) -> dict:

    conn = connect()

    try:
        cursor = conn.execute("""
            INSERT INTO handoffs
            (customer_id, reason, status)
            VALUES (?, ?, 'Pending')
        """, (
            customer_id or None,
            reason
        ))

        conn.commit()

        return {
            "success": True,
            "handoff_id": cursor.lastrowid,
            "message": "تم تسجيل طلب التواصل مع موظف"
        }

    except Exception:
        conn.rollback()

        return {
            "success": False,
            "message": "تعذر تسجيل طلب التحويل"
        }

    finally:
        conn.close()


# Additional tool: Find customer appointments
def get_customer_appointments(
    customer_id: int
) -> dict:

    conn = connect()

    try:
        rows = conn.execute("""
            SELECT appointments.id,
                   appointments.datetime,
                   appointments.service_id,
                   services.name AS service
            FROM appointments
            JOIN services
            ON appointments.service_id = services.id
            WHERE appointments.customer_id = ?
            AND appointments.status = 'Booked'
            AND appointments.datetime > ?
            ORDER BY appointments.datetime
        """, (
            customer_id,
            datetime.now().isoformat(timespec="minutes")
        )).fetchall()

        return {
            "success": bool(rows),
            "appointments": [
                dict(row) for row in rows
            ]
        }

    finally:
        conn.close()      
if __name__ == "__main__":
    print(get_services())