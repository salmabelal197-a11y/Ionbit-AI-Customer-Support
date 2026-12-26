import json, re, secrets
from contextlib import closing
from database import connect
from verification_service import verify_code, issue_demo_code, init_verification
from customer_sessions import init_customer_sessions, get_verified_customer
from pending_service import init_pending, get_pending, clear_pending

def setup():
    init_pending()
    init_customer_sessions()
    init_verification()
    from smart_support import setup as init_support
    init_support()
    with closing(connect()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS pairing(
            cid TEXT PRIMARY KEY, ticket TEXT UNIQUE, expires TEXT, owner INTEGER)""")

def answer(text, action=None):
    return dict(reply=text, sources=[], action_id=action)

def issue(ticket, customer):
    setup()
    with closing(connect()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        r=db.execute("SELECT cid,owner FROM pairing WHERE ticket=? AND expires>CURRENT_TIMESTAMP",(ticket,)).fetchone()
        if not r or r['owner'] not in (None,customer):
            raise ValueError('Invalid ticket or different customer')
        if not db.execute('SELECT 1 FROM customers WHERE id=?',(customer,)).fetchone():
            raise ValueError('Unknown customer')
        db.execute('UPDATE pairing SET owner=?, ticket=NULL WHERE cid=?',(customer,r['cid']))
    return issue_demo_code(r['cid'],customer)

def handle(c,text):
    cid=c['id']
    t=text.strip()
    if c['status']!='bot':
        clear_pending(cid)
        return None
    customer=get_verified_customer(cid)
    if t=='/verify':
        if customer: return answer('الجلسة مفعّلة بالفعل.')
        ticket=secrets.token_hex(6)
        with closing(connect()) as db, db:
            db.execute("""INSERT INTO pairing(cid,ticket,expires)
                VALUES(?,?,datetime('now','+5 minutes'))
                ON CONFLICT(cid) DO UPDATE SET ticket=excluded.ticket, expires=excluded.expires""",(cid,ticket))
        return answer('طلب تحقق تجريبي: '+ticket+'\nبعد إصدار الرمز محلياً أرسل /code ثم مسافة ثم الرمز.')
    if t.lower().startswith('/code') or re.fullmatch(r'\d{6}',t):
        code=t.split()[-1]
        ok=bool(re.fullmatch('[0-9]{6}',code)) and verify_code(cid,code)
        return answer('تم التحقق. أرسل طلب الموعد الآن.' if ok else 'الرمز غير صالح أو انتهت صلاحيته.')
    p=get_pending(cid)
    if t.startswith(('/yes:', '/no:')):
        if not p or t.split(':',1)[1]!=p['action_id']:
            return answer('الطلب منتهي أو تمت معالجته.')
        with closing(connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            q=db.execute("""SELECT p.* FROM pending_actions p
              JOIN customer_sessions s ON s.conversation_id=p.conversation_id AND s.customer_id=p.customer_id
              JOIN conversations c ON c.id=p.conversation_id
              WHERE p.conversation_id=? AND p.action_id=? AND p.expires_at>CURRENT_TIMESTAMP
              AND s.expires_at>CURRENT_TIMESTAMP AND c.status='bot'""",(cid,p['action_id'])).fetchone()
            if not q: return answer('تعذر التأكيد. تحقق من الجلسة والطلب.')
            args=json.loads(q['payload'])
            if args.get('customer_id')!=q['customer_id']: return answer('هوية غير مطابقة.')
            db.execute('DELETE FROM pending_actions WHERE action_id=?',(q['action_id'],))
        if t.startswith('/no:'): return answer('تم رفض الطلب دون تغيير المواعيد.')
        from agent import execute_pending
        try:
            result=execute_pending({'pending':dict(action=q['action'],args=args)},True)
            msg=str(result['message'])
            if result.get('appointment_id'): msg+=' #'+str(result['appointment_id'])
            return answer(msg)
        except Exception:
            return answer('تعذر التأكد من النتيجة. راجع مواعيدك قبل إعادة الطلب.')
    if p and customer==p['customer_id']:
        return answer(p['summary']+'\nاختر تأكيد أو رفض.',p['action_id'])
    return None

def route(c,text):
    from traffic_guard import guarded
    return guarded(c,text,_handle_request)

def _handle_request(c,text):
    if c['channel']=='telegram' and text=='/start' and c['status']=='bot':
        from conversation_service import save_message
        message="أهلاً وسهلاً بك في Ionbit! كيف يمكنني مساعدتك اليوم؟"
        save_message(c['id'],'assistant',message)
        return dict(answer(message),welcome=True)

    from handoff_handler import handle_handoff
    from handoff_service import wants_human
    from conversation_service import save_message
    from agent_core import run_agent
    cid=c['id']
    control=text.strip().lower().startswith(('/code','/verify','/yes:','/no:')) or bool(re.fullmatch(r'\d{6}',text.strip()))
    if c['status']!='bot' and control:
        return dict(answer('انتظر انتهاء محادثة الدعم.'),status=c['status'],conversation_id=cid)
    if c['status']!='bot':
        return handle_handoff(c,text)
    if control:
        result=handle(c,text)
        if not text.startswith(('/yes:', '/no:')):
            return dict(result or answer('Invalid command'),status='bot',conversation_id=cid)
    else:
        from smart_support import respond
        def pending_or_run(cid,text):
            return handle(c,text) or run_agent(cid,text)
        result=respond(c,text,pending_or_run)
    if result.get('reply') is None:
        save_message(cid,'user',text)
        return dict(result,conversation_id=cid)
    save_message(cid,'user',text if not control else ('تأكيد' if text.startswith('/yes:') else 'رفض'))
    save_message(cid,'assistant',result['reply'],result.get('sources',[]))
    result.setdefault('status','bot')
    return dict(result,conversation_id=cid)

if __name__=='__main__':
    print('Demo code:',issue(input('Ticket: ').strip(),int(input('Demo customer ID: '))))
