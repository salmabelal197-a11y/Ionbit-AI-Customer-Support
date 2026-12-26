import re
from contextlib import closing
from database import connect
from traffic_guard import record_tool

def setup():
    with closing(connect()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        names={r[1] for r in db.execute('PRAGMA table_info(conversations)')}
        for key,kind in [('priority',"TEXT DEFAULT 'normal'"),('reason',"TEXT DEFAULT ''"),('offer',"TEXT DEFAULT ''"),('fail_count','INTEGER DEFAULT 0')]:
            if key not in names:
                db.execute(f'ALTER TABLE conversations ADD COLUMN {key} {kind}')

def clean(t):
    return re.sub('[ً-ْـ]','',t.strip().lower()).replace('أ','ا').replace('إ','ا').strip(' !؟?.،')

def respond(c,text,run_agent):
    from handoff_service import wants_human
    cid=c['id']
    t=clean(text)
    en=text.isascii()
    def say(ar,eng):return eng if en else ar
    def reply(msg,status='bot'):
        return dict(reply=msg,sources=[],status=status)
    def update(offer='',fail=0):
        with closing(connect()) as db,db:
            db.execute("UPDATE conversations SET offer=?,fail_count=? WHERE id=? AND status='bot'",(offer,fail,cid))
    def transfer_to_human(reason,summary,priority='normal'):
        record_tool('transfer_to_human')
        with closing(connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            recent=db.execute("SELECT content FROM messages WHERE conversation_id=? AND role='user' ORDER BY id DESC LIMIT 2",(cid,)).fetchall()
            brief=summary[:400]+'\n'+ '\n'.join(r[0][:150] for r in reversed(recent))
            changed=db.execute("""UPDATE conversations SET status='waiting_human',assigned_to=NULL,
                updated_at=CURRENT_TIMESTAMP, summary=?,priority=?,reason=?,offer='',fail_count=0
                WHERE id=? AND status='bot'""",(brief,priority,reason,cid)).rowcount
            if not changed: return reply(None,'waiting_human')
            db.execute("DELETE FROM pending_actions WHERE conversation_id=?",(cid,))
        if reason=='complaint':
            return reply(say('بنعتذر عن التأخير والإزعاج. حوّلنا شكواك لفريق الدعم بأولوية عالية.','Sorry for the inconvenience. Your complaint is in the high-priority support queue.'),'waiting_human')
        return reply(say('حوّلنا طلبك لفريق الدعم. بانتظار انضمام موظف.','Your request is in the support queue. Please wait for staff.'),'waiting_human')
    def offer(summary):
        update(summary[:400])
        return reply(say('المعلومة أو الخدمة المطلوبة غير متوفرة عندي. بتحب أحوّلك لموظف؟ اكتب نعم أو لا.','I cannot find that service or information. Would you like human support? Reply yes or no.'))
    def failed():
        if c.get('fail_count',0)>=1:
            return transfer_to_human('repeated_failure','تعذرت الإجابة مرتين. آخر طلب: '+text,'high')
        update(fail=1)
        return reply(say('تعذر إكمال الطلب. راجع مواعيدك قبل تكرار أي عملية.','I could not complete the request. Check your appointments before retrying.'))
    if c.get('offer'):
        if t in ('اه','اي','نعم','اوك','موافق','تمام','yes','ok','sure'):
            return transfer_to_human('info_not_found',c['offer'])
        if t in ('لا','لا شكرا','no','no thanks'):
            update()
            return reply(say('تمام، رح نكمل هون بدون تحويل.','Okay, we can continue here.'))
        update()
    if re.search(r'عندي شكوى|بدي اشتكي|يومين.{0,35}(بستن|يرد|رد)|صارلي.{0,16}بستنى|بدي اقدم شكوى|i have a complaint|waiting for two days',t):
        return transfer_to_human('complaint','شكوى عميل: '+text,'high')
    if wants_human(text) or t in ('/human','بدي احكي مع موظف','اريد التحدث مع موظف','human agent','live agent'):
        return transfer_to_human('customer_request','طلب مساعدة موظف: '+text)
    if re.search(r'(بدي|اريد|اطلب|محتاج).{0,12}(استرد|استرج|ترجعولي|تعديل عقد|اعدل عقد)|i (want|need) (a refund|to change my contract)',t):
        return transfer_to_human('sensitive_request',text,'high')
    if re.search(r'(تصميم|تطوير) (ال)?العاب|game (development|design)',t):
        return offer(text)
    try: result=run_agent(cid,text)
    except Exception: return failed()
    intent=result.pop('escalation',None)
    if intent:
        reason,summary,priority=intent
        if reason=='info_not_found':return offer(summary)
        if reason=='repeated_failure':return failed()
        if reason in ('complaint','customer_request','sensitive_request'):
            return transfer_to_human(reason,summary,'high' if reason!='customer_request' or priority=='high' else 'normal')
    if not result.get('reply'):return failed()
    update()
    return result
