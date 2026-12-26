import time, math, logging
from contextvars import ContextVar
from contextlib import closing
from database import connect

calls=ContextVar("ionbit_tools",default=None)
def record_tool(name):
    names=calls.get()
    if names is not None:
        names.append(str(name)[:70])

def reserve(keys, clock=None, factory=connect):
    with closing(factory()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        now=time.time() if clock is None else clock
        db.execute("CREATE TABLE IF NOT EXISTS rate_events(bucket TEXT NOT NULL, ts REAL NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS rate_time ON rate_events(ts)")
        db.execute("CREATE INDEX IF NOT EXISTS rate_bucket ON rate_events(bucket,ts)")
        db.execute("DELETE FROM rate_events WHERE ts<=?",(now-60,))
        wait=0
        for key in keys:
            n,first=db.execute("SELECT count(*),min(ts) FROM rate_events WHERE bucket=?",(key,)).fetchone()
            if n>=20:
                wait=max(wait,1,math.ceil(first+60-now))
        if not wait:
            db.executemany("INSERT INTO rate_events VALUES (?,?)",[(k,now) for k in keys])
        return wait

def guarded(c,text,handler):
    from customer_sessions import get_verified_customer
    start=time.perf_counter()
    names=[]
    token=calls.set(names)
    cid=c['id']
    status='error'
    base=dict(tools=[],conversation_id=cid,status=c['status'],sources=[])
    try:
        keys=['chat:'+cid]
        customer=get_verified_customer(cid)
        if customer is not None:
            keys.append('customer:'+str(customer))
        wait=reserve(keys)
        ar=any('\u0600'<=ch<='\u06ff' for ch in text) or text.startswith('/')
        if wait:
            status='limited'
            msg=(f'وصلت لحد 20 رسالة بالدقيقة. جرّب بعد {wait} ثانية.' if ar else
                 f'You reached 20 messages per minute. Please try again in {wait} seconds.')
            return dict(base,reply=msg,limited=True,retry_after=wait)
        result=handler(c,text)
        result["tools"]=list(names)
        status='ok'
        return result
    except Exception as exc:
        status=type(exc).__name__
        return dict(base,reply='تعذر إتمام الطلب مؤقتاً. راجع مواعيدك قبل تكرار أي عملية.\nTemporary issue. Please check your appointments before retrying.')
    finally:
        calls.reset(token)
        logging.getLogger('uvicorn.error').info(
            'channel=%s cid=%s tools=%s ms=%d status=%s',
            c['channel'],cid,','.join(names) or '-',(time.perf_counter()-start)*1000,status)
