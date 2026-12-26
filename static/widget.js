(() => {
    const api = new URL(document.currentScript.src).origin;

    let session = localStorage.getItem("ionbit_session");

    if (!session) {
        session = crypto.randomUUID();
        localStorage.setItem("ionbit_session", session);
    }

    const root = document.createElement("div");
    document.body.appendChild(root);

    const shadow = root.attachShadow({mode: "open"});

    shadow.innerHTML = `
    <style>
    * { box-sizing: border-box; }

    button, input {
        font-family: Arial, sans-serif;
    }

    button { cursor: pointer; }

    #launcher {
        position: fixed;
        bottom: 22px;
        right: 22px;
        width: 62px;
        height: 62px;
        border: 0;
        border-radius: 50%;
        background: #3924b8;
        color: white;
        font-size: 27px;
        box-shadow: 0 5px 20px #0003;
        z-index: 99999;
    }

    #panel {
        position: fixed;
        bottom: 96px;
        right: 22px;
        width: 370px;
        max-width: calc(100vw - 30px);
        height: 520px;
        max-height: calc(100dvh - 120px);
        background: white;
        border-radius: 18px;
        box-shadow: 0 8px 35px #0003;
        overflow: hidden;
        display: none;
        flex-direction: column;
        font-family: Arial, sans-serif;
        z-index: 99999;
        color: #17134c;
    }

    #header {
        background: linear-gradient(135deg,#17105e,#3924b8);
        color: white;
        padding: 18px;
    }

    #header strong { font-size: 19px; }

    #status {
        font-size: 12px;
        color: #40e5ce;
        margin-top: 6px;
    }

    #close {
        float: right;
        border: 0;
        background: transparent;
        color: white;
        font-size: 22px;
    }

    #messages {
        flex: 1;
        overflow-y: auto;
        padding: 15px;
        background: #f5f6fc;
    }

    .message {
        padding: 11px 14px;
        margin-bottom: 10px;
        border-radius: 13px;
        max-width: 88%;
        font-size: 14px;
        line-height: 1.7;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
    }

    .assistant {
        background: white;
        color: #17134c;
        margin-right: auto;
        border: 1px solid #e6e6f0;
    }

    .user {
        background: #3924b8;
        color: white;
        margin-left: auto;
    }

    .source {
        font-size: 11px;
        background: #dffaf5;
        color: #17695e;
        padding: 5px 8px;
        border-radius: 7px;
        margin-top: 6px;
    }

    #quick {
        display: flex;
        flex-wrap: wrap;
        gap: 5px;
        padding: 10px;
    }

    #quick button {
        border: 1px solid #3924b8;
        background: white;
        color: #3924b8;
        border-radius: 15px;
        padding: 6px 10px;
        font-size: 12px;
    }

    #typing {
        padding: 4px 15px;
        font-size: 12px;
        color: #777;
        display: none;
    }

    #form {
        display: flex;
        gap: 8px;
        padding: 12px;
        border-top: 1px solid #eee;
    }

    #input {
        flex: 1;
        min-width: 0;
        padding: 11px;
        border: 1px solid #ddd;
        border-radius: 20px;
        outline: none;
    }

    #send {
        background: #3924b8;
        color: white;
        border: 0;
        border-radius: 20px;
        padding: 10px 15px;
    }

    button:disabled {
        opacity: 0.5;
        cursor: default;
    }
    
    .staff {
        background: #d8f8ef;
        color: #125e50;
        margin-right: auto;
        border: 1px solid #82dbc7;
    }

</style>

    <button id="launcher" aria-label="Open chat">💬</button>

    <section id="panel">
        <div id="header">
            <button id="close" aria-label="Close chat">×</button>
            <strong>Ionbit AI Assistant</strong>
            <div id="status">● Online | متصل الآن</div>
        </div>

        <div id="messages"></div>

        <div id="typing" dir="rtl">يكتب الآن...</div>

        <div id="quick">
            <button data-text="شو خدماتكم؟">الخدمات</button>
            <button data-text="شو أسعاركم؟">الأسعار</button>
            <button data-text="بدي أحجز موعد">حجز موعد</button>
            <button data-text="بدي أحكي مع موظف">تحدث مع موظف</button>
        </div>

        <form id="form">
            <input id="input" dir="auto"
                   placeholder="اكتب رسالتك..."
                   autocomplete="off" required>
            <button id="send">إرسال</button>
        </form>
    </section>
    `;

    const $ = id => shadow.getElementById(id);

    let busy = false;
    let history = [];

    try {
        history = JSON.parse(
            localStorage.getItem("ionbit_history_" + session) || "[]"
        );
    } catch {
        history = [];
    }

    function render(role, text, sources = []) {
        const div = document.createElement("div");

        div.className = "message " + role;
        div.dir = "auto";
        div.textContent = text;

        const names = new Set();

        for (const source of sources) {
            const name = typeof source === "string"
                ? source
                : source.source || source.filename;

            if (name) names.add(name);
        }

        for (const name of names) {
            const tag = document.createElement("div");
            tag.className = "source";
            tag.textContent = "المصدر: " + name;
            div.appendChild(tag);
        }

        $("messages").appendChild(div);
        $("messages").scrollTop = $("messages").scrollHeight;
    }

    function addMessage(role, text, sources = []) {
        render(role, text, sources);

        history.push({role, text, sources});

        localStorage.setItem(
            "ionbit_history_" + session,
            JSON.stringify(history.slice(-100))
        );
    }

    if (history.length) {
        history.forEach(m => render(m.role, m.text, m.sources));
    } else {
        addMessage(
            "assistant",
            "أهلاً وسهلاً بك في Ionbit! كيف يمكنني مساعدتك اليوم؟"
        );
    }

    $("launcher").onclick = () => {
        $("panel").style.display =
            $("panel").style.display === "flex" ? "none" : "flex";
    };

    $("close").onclick = () => {
        $("panel").style.display = "none";
    };

    async function send(text) {
        text = text.trim();

        if (!text || busy) return;

        busy = true;
        $("send").disabled = true;
        $("typing").style.display = "block";

        if (/^\/code|^\d{6}$/i.test(text)) render("user","••••••");
        else if(text.startsWith("/yes:") || text.startsWith("/no:")) render("user",text.startsWith("/yes:")?"تأكيد":"رفض");
        else addMessage("user", text);
        $("input").value = "";

        try {
            const response = await fetch(api + "/api/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({
                    conversation_id: session,
                    channel: "web",
                    text: text
                })
            });

            if (!response.ok) throw new Error("Request failed");

            const data = await response.json();

            $("messages").querySelectorAll(".decision").forEach(b=>b.remove());
            if (data.reply) {
                addMessage(
                    "assistant",
                    data.reply,
                    data.sources || []
                );
            }

            if(data.action_id){
                const box=document.createElement("div");
                box.className="decision";
                for(const [label,cmd,color] of [["تأكيد","/yes:","#3924b8"],["رفض","/no:","#8c3048"]]){
                    const b=document.createElement("button");
                    b.textContent=label;
                    b.style.cssText="border:0;border-radius:14px;padding:10px 20px;margin:5px;color:white;background:"+color;
                    b.onclick=()=>send(cmd+data.action_id);
                    box.append(b);
                }
                $("messages").append(box);
                $("messages").scrollTop=$("messages").scrollHeight;
            }
            if (data.status === "waiting_human") {
                $("status").textContent = "بانتظار فريق الدعم";
            } else if (data.status === "human") {
                $("status").textContent = "متصل مع فريق الدعم";
            } else {
                $("status").textContent = "● Online | متصل الآن";
            }

        } catch {
            addMessage(
                "assistant",
                "عذراً، حدث خطأ مؤقت. يرجى المحاولة مرة أخرى."
            );
        } finally {
            busy = false;
            $("send").disabled = false;
            $("typing").style.display = "none";
        }
    }

    $("form").onsubmit = event => {
        event.preventDefault();
        send($("input").value);
    };

    shadow.querySelectorAll("#quick button").forEach(button => {
        button.onclick = () => send(button.dataset.text);
    });

    const cursorKey = "ionbit_staff_cursor_" + session;

    let lastStaffId = Number(
        localStorage.getItem(cursorKey) || 0
    );

    let polling = false;

    async function pollStaffUpdates(){

        if(polling || busy) return;

        polling = true;

        try{

            const response = await fetch(
                api + "/api/web/updates?after=" + lastStaffId,
                {
                    headers: {
                        "X-Session-ID": session
                    },
                    cache: "no-store"
                }
            );

            if(!response.ok) return;

            const data = await response.json();

            if(data.status === "waiting_human"){

                $("status").textContent =
                    "بانتظار فريق الدعم";

            }else if(data.status === "human"){

                $("status").textContent =
                    "متصل مع موظف الدعم";

            }else{

                $("status").textContent =
                    "● Online | متصل الآن";
            }

            for(const message of data.messages){

                if(message.id <= lastStaffId) continue;

                addMessage(
                    "staff",
                    "فريق الدعم | Ionbit\n" + message.content
                );

                lastStaffId = message.id;

                localStorage.setItem(
                    cursorKey,
                    String(lastStaffId)
                );
            }

        }catch(error){

            console.warn("Staff updates unavailable");

        }finally{

            polling = false;
        }
    }

    setInterval(pollStaffUpdates, 3000);
    pollStaffUpdates();

})();
