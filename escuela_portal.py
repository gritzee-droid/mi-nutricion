import os, json, re, secrets, hmac, time, hashlib
from pathlib import Path
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string, abort, jsonify, send_file, make_response
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg
from psycopg.rows import dict_row
ROOT=Path(__file__).parent
PROGRAM=json.loads((ROOT/"escuela_programa.json").read_text())
DEMO=(ROOT/"escuela/index.html").read_text()
CSS=re.search(r"<style>(.*?)</style>",DEMO,re.S).group(1)
ADMIN=os.getenv("ADMIN_KEY","")
SECRET=os.getenv("SESSION_SECRET","")
DB=os.getenv("DATABASE_URL","")
configured=bool(len(ADMIN)>=16 and len(SECRET)>=32)
app=Flask(__name__)
app.secret_key=SECRET if len(SECRET)>=32 else secrets.token_hex(32)
app.config.update(SESSION_COOKIE_SECURE=True,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",MAX_CONTENT_LENGTH=16000,PERMANENT_SESSION_LIFETIME=3600)
attempts={}
def db():
    return psycopg.connect(DB,row_factory=dict_row,connect_timeout=5)
def setup():
    if not DB or not configured:return False
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS school_users(id uuid PRIMARY KEY, name text NOT NULL, normalized text UNIQUE NOT NULL, passhash text NOT NULL, allowed integer[] NOT NULL DEFAULT ARRAY[]::integer[], progress jsonb NOT NULL DEFAULT '{}'::jsonb, graduated boolean NOT NULL DEFAULT false, active boolean NOT NULL DEFAULT true)""")
    return True
def ready():
    try:return setup()
    except Exception:return False
def csrf():
    if "csrf" not in session:session["csrf"]=secrets.token_urlsafe(24)
    return session["csrf"]
def check():
    t=request.headers.get("X-CSRF-Token") if request.is_json else request.form.get("csrf")
    if not t or not hmac.compare_digest(session.get("csrf",""),t):abort(403)
def rate():
    now=time.monotonic()
    ip=request.remote_addr or "unknown"
    key=hashlib.sha256(ip.encode()).hexdigest()
    if len(attempts)>2000:attempts.clear()
    a=[t for t in attempts.get(key,[]) if now-t<300]
    if len(a)>=10:abort(429)
    attempts[key]=a+[now]
def admin(fn):
    @wraps(fn)
    def inner(*a,**kw):
        if not configured or session.get("role")!="docente":return redirect("/docente")
        return fn(*a,**kw)
    return inner
def user():
    if session.get("role")!="consultante" or not ready():return None
    with db() as c:return c.execute("SELECT * FROM school_users WHERE id=%s AND active=true",(session["uid"],)).fetchone()
def allowed(u,m):
    return m in u["allowed"] and (m!=7 or all(u["progress"].get(str(n),0)>=len(PROGRAM[n]["items"]) for n in range(7)))
def view(body,**kw):
    return render_template_string("""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Escuela de Diabetes · Grecia García</title><style>"""+CSS+""" .form label{font-weight:700;display:block;margin:14px 0 5px}.form input:not([type=checkbox]){width:100%;font:inherit;padding:12px;border:2px solid #d7e4f1;border-radius:12px;color:#15365f}.form input[type=checkbox]{accent-color:#0758b8;width:19px;height:19px}.form .check{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:500}.btn{text-decoration:none;display:inline-block;text-align:center}.boxlink{display:block;text-decoration:none;color:#15365f}.actionrow{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.muted{color:#60748f}.warning{background:#fff6e5;padding:14px;border-radius:14px}.slides{min-height:460px}.slides:fullscreen{background:white;display:flex;flex-direction:column;justify-content:center;padding:5vw;overflow:auto}.slides:fullscreen #notes{display:none!important}.slides h2{font-size:clamp(30px,5vw,55px)}.slides p:not(.eyebrow){font-size:clamp(20px,2.8vw,32px)}.slides #notes{font-size:15px;background:#e9f4ff;padding:12px;border-radius:12px}.teaching-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:9px;margin:12px 0}.teaching-grid div{background:#edf6ff;border:1px solid #d0e5fa;border-radius:16px;padding:12px;font-weight:750;font-size:clamp(16px,2vw,24px);text-align:center}.slides:fullscreen p:not(.eyebrow){font-size:clamp(18px,2.3vw,29px)}.fieldgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.codeword{font-size:24px;word-break:break-all;letter-spacing:1px}.plate{width:190px;height:190px;border-radius:50%;background:conic-gradient(#91cda9 0deg 180deg,#a4c8f7 180deg 270deg,#f3d58c 270deg);border:7px solid #e3ebf4;margin:20px auto}</style></head><body><header><div class="head"><img src="https://mi-nutricion-grecia-demo.onrender.com/logo.svg" alt="Logo de Grecia García"><div class="brand"><b>Grecia García</b><small>Escuela de educación en diabetes</small></div><a class="btn alt" style="min-height:0;padding:6px 12px;font-size:13px" href="/">Inicio</a></div></header><main>"""+body+"""</main><footer>Educación en diabetes tipo 2 · No sustituye indicaciones individuales. <a href="https://www.adces.org/diabetes-education-dsmes/adces7-self-care-behaviors">Modelo ADCES7</a>. Contenido educativo original; módulo 1 inspirado también en Viviendo sanamente con diabetes tipo 2, AMD.</footer></body></html>""",csrf=csrf(),**kw)
@app.after_request
def headers(r):
    r.headers["Cache-Control"]="no-store"
    r.headers["X-Content-Type-Options"]="nosniff"
    r.headers["Referrer-Policy"]="no-referrer"
    r.headers["X-Frame-Options"]="DENY"
    return r
@app.get("/")
def home():
    return view("""<section class="hero"><div><p class="eyebrow">Tu escuela de autocuidado</p><h1>Aprendiendo a cuidarme</h1><p>Pequeños pasos para tomar decisiones con confianza.</p></div><div id="welcomeGluco" style="width:120px;flex-shrink:0"></div><script>function gluco(mood='welcome',small=false){const joy=mood==='joy',think=mood==='think',care=mood==='care';const eyes=joy?'<path d="M49 55q8-12 16 0m17 0q8-12 16 0" fill="none" stroke="#173b69" stroke-width="5" stroke-linecap="round"/>':think?'<ellipse cx="57" cy="56" rx="6" ry="9" fill="#173b69"/><ellipse cx="88" cy="54" rx="6" ry="9" fill="#173b69"/><path d="M48 40l15-4m19 0 13 5" stroke="#173b69" stroke-width="3" stroke-linecap="round"/>':'<ellipse cx="56" cy="55" rx="8" ry="11" fill="#173b69"/><ellipse cx="89" cy="55" rx="8" ry="11" fill="#173b69"/><circle cx="58" cy="51" r="2.5" fill="white"/><circle cx="91" cy="51" r="2.5" fill="white"/>';const mouth=joy?'<path d="M59 75q13 18 27 0Z" fill="#173b69"/><path d="M66 81q8 7 14 0" stroke="#f7b9ba" stroke-width="3" stroke-linecap="round"/>':think?'<ellipse cx="74" cy="76" rx="5" ry="6" fill="#173b69"/>':'<path d="M61 73q12 12 24 0" fill="none" stroke="#173b69" stroke-width="4" stroke-linecap="round"/>';const arms=joy?'M32 85Q13 80 7 58 M112 85Q131 80 137 58':think?'M32 84Q14 101 31 109 M112 84Q137 89 116 62':care?'M32 84Q14 100 36 111 M112 84Q130 101 107 111':'M32 83Q14 101 11 83 M112 83Q132 85 135 60';return '<svg class="gluco '+(small?'mini ':'')+'mood-'+mood+'" viewBox="0 0 146 160" role="img" aria-label="Gluco '+(joy?'celebrando':think?'pensando':care?'acompañándote':'saludando')+'"><ellipse cx="73" cy="150" rx="43" ry="5" fill="#9ab8dc" opacity=".25"/><path d="M49 123l-5 18H31m65-18 6 18h13" stroke="#0758b8" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="'+arms+'" fill="none" stroke="#0758b8" stroke-width="10" stroke-linecap="round"/><rect x="64" y="4" width="18" height="25" rx="5" fill="#c6d8ea"/><path d="M68 8h10" stroke="#8fa9c5" stroke-width="2"/><rect x="29" y="19" width="88" height="111" rx="30" fill="#03468d"/><rect x="25" y="15" width="90" height="110" rx="29" fill="#197bd9"/><path d="M35 33Q40 24 53 24" stroke="#75baff" stroke-width="4" stroke-linecap="round" fill="none"/><rect x="35" y="29" width="70" height="57" rx="18" fill="#dff2ff"/><ellipse cx="43" cy="69" rx="6" ry="3" fill="#f0a9b6" opacity=".7"/><ellipse cx="98" cy="69" rx="6" ry="3" fill="#f0a9b6" opacity=".7"/>'+eyes+mouth+'<circle cx="71" cy="106" r="12" fill="#a8d5ff"/><path d="m65 106 4 4 8-9" fill="none" stroke="#0758b8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'};document.getElementById('welcomeGluco').innerHTML=gluco();document.querySelector('#welcomeGluco .gluco').style.maxWidth='100%';</script></section><div class="card">El autocuidado es una habilidad que se aprende con la práctica.</div><div class="fieldgrid"><section class="card"><p class="eyebrow">Mi aprendizaje</p><h2>Consultantes</h2><p>Ingresa con el nombre y la clave que te proporcionó tu educadora.</p><a class="btn full" href="/consultantes">Entrar</a></section><section class="card"><p class="eyebrow">Acceso privado</p><h2>Portal docente</h2><p>Presentaciones, seguimiento y autorización de lecciones.</p><a class="btn alt full" href="/docente">Entrar</a></section></div><section class="card"><h3>Conoce la escuela</h3><p>Explora el primer comportamiento sin registrarte.</p><a class="btn alt" href="/demo">Probar demostración</a></section>""")
@app.get("/demo")
def demo():return send_file(ROOT/"escuela/index.html")
@app.route("/consultantes",methods=["GET","POST"])
def login():
    if user():return redirect("/mi-camino")
    available=ready()
    msg=""
    if request.method=="POST":
        check();rate()
        if not available:abort(503)
        name=request.form.get("nombre","").strip().casefold()
        key=request.form.get("clave","")
        with db() as c:u=c.execute("SELECT * FROM school_users WHERE normalized=%s AND active=true",(name,)).fetchone()
        if u and check_password_hash(u["passhash"],key):
            session.clear();session.permanent=True;session.update(role="consultante",uid=str(u["id"]));return redirect("/mi-camino")
        msg="No se reconoce el nombre o la clave."
    return view("""<section class="card form"><p class="eyebrow">Mi escuela</p><h1>Acceso de consultantes</h1>{% if available %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><label for="nombre">Nombre de acceso</label><input id="nombre" name="nombre" required maxlength="80" autocomplete="username"><label for="clave">Clave de acceso (una sola palabra)</label><input id="clave" type="password" name="clave" required maxlength="100" autocomplete="current-password"><p class="muted">{{msg}}</p><button class="btn full">Entrar</button></form>{% else %}<p class="warning">El registro privado está pendiente de configuración. Por ahora utiliza la demostración; no introduzcas datos personales.</p><a class="btn" href="/demo">Probar sin registro</a>{% endif %}</section>""",available=available,msg=msg)
@app.route("/docente",methods=["GET","POST"])
def teacher_login():
    if configured and session.get("role")=="docente":return redirect("/panel")
    msg=""
    if request.method=="POST":
        check();rate()
        if not configured:abort(503)
        if hmac.compare_digest(request.form.get("clave",""),ADMIN):
            session.clear();session.permanent=True;session["role"]="docente";return redirect("/panel")
        msg="Clave incorrecta."
    return view("""<section class="card form"><p class="eyebrow">Acceso privado</p><h1>Portal docente</h1>{% if configured %}<form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><label for="clave">Clave privada docente</label><input id="clave" name="clave" type="password" maxlength="300" required autocomplete="current-password"><p>{{msg}}</p><button class="btn full">Entrar</button></form>{% else %}<p class="warning">Acceso privado pendiente de activación por la titular del sitio. No hay contraseña pública ni acceso a materiales docentes sin autenticar.</p>{% endif %}</section>""",configured=configured,msg=msg)
@app.get("/panel")
@admin
def panel():
    available=ready()
    users=[]
    if available:
        with db() as c:users=c.execute("SELECT id,name,allowed,progress,graduated,active FROM school_users ORDER BY name").fetchall()
    return view("""<section class="unit"><p class="eyebrow">Portal docente</p><h2>Bienvenida, Grecia</h2><p>Educación, acompañamiento y autonomía.</p></section><section class="card"><h2>Mis clases</h2><p>Presentaciones para Zoom y notas docentes.</p>{% for p in program %}<div class="future"><span>{{p.icon}}</span><b>{{p.title}}{% if loop.index>1 %}<small> · borrador para revisión docente</small>{% endif %}</b><a class="btn alt" href="/clase/{{loop.index0}}">Abrir</a></div>{% endfor %}</section><section class="card form"><h2>Mis consultantes</h2>{% if available %}<form method="post" action="/registro"><input type="hidden" name="csrf" value="{{csrf}}"><label>Nombre de acceso (preferiblemente alias)</label><input name="nombre" maxlength="80" required><small>No registres diagnósticos, tratamientos ni resultados clínicos. Informa a la persona sobre el almacenamiento y obtén su autorización.</small><label class="check"><input type="checkbox" required name="consent"> Confirmo autorización para guardar el acceso y avance educativo.</label><button class="btn">Crear acceso</button></form>{% for u in users %}<div class="future"><b>{{u.name}}<small> · {{u.allowed|length}} contenidos autorizados{% if not u.active %} · suspendido{% endif %}</small></b><a class="btn alt" href="/gestionar/{{u.id}}">Gestionar</a></div>{% endfor %}{% else %}<p class="warning">El almacenamiento privado aún no está configurado. No se pueden registrar consultantes reales.</p>{% endif %}</section><form action="/salir" method="post"><input type="hidden" name="csrf" value="{{csrf}}"><button class="btn alt">Cerrar sesión</button></form>""",program=PROGRAM,available=available,users=users)
def keygen():return "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(18))
@app.post("/registro")
@admin
def register():
    check()
    if not ready():abort(503)
    if request.form.get("consent")!="on":abort(400)
    name=request.form.get("nombre","").strip()
    if not name or len(name)>80:abort(400)
    k=keygen()
    import uuid
    try:
        with db() as c:c.execute("INSERT INTO school_users(id,name,normalized,passhash,allowed) VALUES(%s,%s,%s,%s,%s)",(uuid.uuid4(),name,name.casefold(),generate_password_hash(k),[0]))
    except psycopg.errors.UniqueViolation:return view('<section class="card">Ese nombre de acceso ya existe. Elige otro alias.<p><a href="/panel">Volver</a></p></section>'),409
    return view("""<section class="card"><h2>Acceso creado</h2><p>Nombre: {{name}}</p><p>Clave de una palabra: <strong class="codeword">{{k}}</strong></p><p>Compártela por un canal privado. No se volverá a mostrar; puedes regenerarla.</p><a class="btn" href="/panel">Volver</a></section>""",name=name,k=k)
@app.route("/gestionar/<uuid:uid>",methods=["GET","POST"])
@admin
def manage(uid):
    if not ready():abort(503)
    with db() as c:
        u=c.execute("SELECT * FROM school_users WHERE id=%s",(uid,)).fetchone()
        if not u:abort(404)
        if request.method=="POST":
            check()
            action=request.form.get("action")
            if action=="reset":
                k=keygen();c.execute("UPDATE school_users SET passhash=%s WHERE id=%s",(generate_password_hash(k),uid))
                return view("""<section class="card"><h2>Nueva clave</h2><p class="codeword">{{k}}</p><p>La clave anterior deja de funcionar para nuevos ingresos.</p><a class="btn" href="/panel">Volver</a></section>""",k=k)
            if action=="delete":
                c.execute("DELETE FROM school_users WHERE id=%s",(uid,));return redirect("/panel")
            selected=[n for n in range(len(PROGRAM)) if str(n) in request.form.getlist("allowed")]
            graduate=request.form.get("graduate")=="on" and u["progress"].get("7",0)>=len(PROGRAM[7]["items"])
            c.execute("UPDATE school_users SET allowed=%s,graduated=%s,active=%s WHERE id=%s",(selected,graduate,request.form.get("active")=="on",uid))
            return redirect(url_for("manage",uid=uid))
    return view("""<section class="card form"><h2>{{u.name}}</h2><p>Control de acceso y avance</p><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><input type="hidden" name="action" value="save">{% for p in program %}<label class="check"><input type="checkbox" name="allowed" value="{{loop.index0}}" {% if loop.index0 in u.allowed %}checked{% endif %}> {{p.title}} · {{u.progress.get(loop.index0|string,0)}}/{{p['items']|length}}</label>{% endfor %}<label class="check"><input type="checkbox" name="active" {% if u.active %}checked{% endif %}> Acceso activo</label><label class="check"><input type="checkbox" name="graduate" {% if u.graduated %}checked{% endif %} {% if not can_graduate %}disabled{% endif %}> Autorizar alta educativa tras comprobar habilidades</label><button class="btn">Guardar autorizaciones</button></form><small>La graduación requiere completar los siete comportamientos y la integración. El conteo de carbohidratos se habilita por separado.</small></section><section class="card"><form method="post"><input type="hidden" name="csrf" value="{{csrf}}"><button class="btn alt" name="action" value="reset">Generar nueva clave</button></form><form method="post" onsubmit="return confirm('¿Eliminar esta cuenta y todo su avance?')"><input type="hidden" name="csrf" value="{{csrf}}"><button class="reset" name="action" value="delete">Eliminar cuenta y avance</button></form></section><a class="btn alt" href="/panel">Volver</a>""",u=u,program=PROGRAM,can_graduate=u["progress"].get("7",0)>=len(PROGRAM[7]["items"]))
@app.get("/mi-camino")
def path():
    u=user()
    if not u:return redirect("/consultantes")
    avail=[allowed(u,m) for m in range(len(PROGRAM))]
    return view("""<section class="unit"><p class="eyebrow">Mi escuela de autocuidado</p><h2>Hola, {{u.name}}</h2><p>Tu cifra de glucosa es información, no una calificación.</p></section><section class="card"><h2>Mi camino</h2>{% for p in program %}<div class="future"><span>{{p.icon}}</span><b>{{p.title}}<small> · {{u.progress.get(loop.index0|string,0)}}/{{p['items']|length}}</small></b>{% if avail[loop.index0] %}<a class="btn" href="/modulo/{{loop.index0}}">Entrar</a>{% else %}<span aria-label="Pendiente de autorización">🔒</span>{% endif %}</div>{% endfor %}</section>{% if u.graduated %}<section class="card"><h2>🎓 ¡Has concluido tu etapa educativa!</h2><p>Reconocimiento a {{u.name}} por completar el programa educativo. Continúa el seguimiento y tu alimentación personalizada.</p><a class="btn" href="https://mi-nutricion-grecia-demo.onrender.com">Mi alimentación</a><button class="btn alt" onclick="window.print()">Imprimir reconocimiento</button></section>{% endif %}<form action="/salir" method="post"><input type="hidden" name="csrf" value="{{csrf}}"><button class="btn alt">Cerrar sesión</button></form>""",u=u,program=PROGRAM,avail=avail)
@app.get("/modulo/<int:m>")
def module(m):
    u=user()
    if not u:return redirect("/consultantes")
    if not 0<=m<len(PROGRAM) or not allowed(u,m):abort(403)
    # Reuse the approved visual lesson path, replacing its public demo state with server-backed state.
    data=json.dumps(PROGRAM[m]["items"],ensure_ascii=False).replace("</","<\\/")
    initial=min(len(PROGRAM[m]["items"]),u["progress"].get(str(m),0))
    html=re.sub(r"const L=\[[\s\S]*?\n\];",lambda _: "const L="+data+";",DEMO,count=1)
    html=html.replace("let done=0;try{done=Math.max(0,Math.min(L.length,Math.floor(Number(localStorage.getItem('gg-diabetes-demo-progress-v1'))||0)))}catch(e){}",f"let done={initial};")
    html=html.replace("try{localStorage.setItem('gg-diabetes-demo-progress-v1',String(done))}catch(e){}","")
    html=html.replace("function resetDemo(){if(confirm('¿Quieres reiniciar el avance de esta demostración?')){done=0;map()}}","function resetDemo(){}")
    html=html.replace('<button class="reset" onclick="resetDemo()">Reiniciar mi demostración</button>','<a class="btn alt" href="/mi-camino">Volver a mis comportamientos</a>')
    html=html.replace("function complete(){if(!r)return;done=Math.max(done,i+1);save();stage=2;draw();topPage()}",f"""async function complete(){{if(!r)return;try{{const res=await fetch('/avance/{m}',{{method:'POST',headers:{{'Content-Type':'application/json','X-CSRF-Token':{json.dumps(csrf())}}},body:JSON.stringify({{lesson:i}})}});if(!res.ok)throw Error();const result=await res.json();done=result.done;save();stage=2;draw();topPage()}}catch(e){{alert('No se pudo guardar el avance. Inténtalo de nuevo.')}}}}""")
    html=html.replace("Comportamiento 01",("Contenido complementario" if m>=7 else f"Comportamiento {m+1:02d}")).replace("Aprendo a alimentarme",PROGRAM[m]["title"]).replace("12 pequeñas lecciones",f"{len(PROGRAM[m]['items'])} pequeñas lecciones").replace("Demostración pública. Avance guardado solo en este navegador, sin datos personales.","Avance educativo guardado en tu cuenta.")
    html=html.replace("vis()+talk(a[2],'care')","("+("vis()" if m==0 else "''")+")+talk(a[2],'care')").replace("art[i].join(' ')",("art[i].join(' ')" if m==0 else json.dumps(PROGRAM[m]["icon"],ensure_ascii=False)))
    html=html.replace("icons[j]",("icons[j]" if m==0 else json.dumps(PROGRAM[m]["icon"],ensure_ascii=False)))
    html=html.replace("¡Primer comportamiento completado!","¡Módulo completado!").replace("¡Completaste el primer comportamiento!","¡Completaste este módulo!")
    if m!=0:
        html=html.replace("Elige una acción para esta semana: medir una porción, reconocer carbohidratos en tu desayuno o comparar etiquetas. Coméntala con tu educadora.","Elige una acción que puedas practicar esta semana y coméntala con tu educadora.")
        html=html.replace("Cada paso te ayuda a comprender mejor tu alimentación.","Cada paso te ayuda a desarrollar habilidades de autocuidado.")
    if m==7:html=html.replace("'+(i+1)+' / '+L.length","'+(i+1)+' / '+L.length")
    return html
@app.post("/avance/<int:m>")
def progress(m):
    check()
    u=user()
    if not u or not 0<=m<len(PROGRAM) or not allowed(u,m):abort(403)
    try:n=int(request.json["lesson"])
    except Exception:abort(400)
    with db() as c:
        row=c.execute("SELECT * FROM school_users WHERE id=%s AND active=true FOR UPDATE",(u["id"],)).fetchone()
        if not row or not allowed(row,m):abort(403)
        old=row["progress"];prev=old.get(str(m),0)
        if not 0<=n<len(PROGRAM[m]["items"]) or n>prev:abort(400)
        old[str(m)]=max(prev,n+1)
        c.execute("UPDATE school_users SET progress=%s::jsonb WHERE id=%s",(json.dumps(old),u["id"]))
    return jsonify(done=old[str(m)])
@app.get("/clase/<int:m>")
@admin
def classroom(m):
    if not 0<=m<len(PROGRAM):abort(404)
    p=PROGRAM[m]
    notes0=["Explora conocimientos y creencias previas. Escucha sin corregir de inmediato.","Pide ejemplos de los seis nutrimentos y explica que un alimento aporta más de uno.","Clasifica alimentos cotidianos con los ocho grupos del sistema de equivalentes.","Identifica fuentes de carbohidratos; evita enseñar conteo formal salvo indicación.","Compara fruta entera con jugo y explica que la respuesta varía.","Distingue calidad y cantidad de grasas con ejemplos.","Relaciona las seis características con presupuesto y preferencias.","Usa tazas y cucharas reales; las manos solo orientan.","Revisa horarios en función de la rutina y riesgo de glucosa baja.","No presentes endulzantes como obligación; prioriza agua según indicación.","Usa empaques reales con los cinco sellos.","Compara tablas con la misma cantidad de referencia."]
    slides=[[p["title"],"¿Qué sabes de este tema? ¿Qué te gustaría comprender mejor?","El autocuidado es una habilidad que se aprende con la práctica.","Explora ideas previas y acuerda objetivos."]]
    if m==0:slides.append(["Glucosa, insulina y diabetes","La glucosa es combustible. La insulina ayuda al cuerpo a regularla; en diabetes tipo 2 la respuesta a la insulina es menor y su producción puede no cubrir las necesidades.","Tu cifra de glucosa es información, no una calificación.","Usa una analogía sencilla sin afirmar que todas las células necesitan insulina para captar glucosa."])
    for j,a in enumerate(p["items"]):
        slides.append([a[0],a[1],a[2],notes0[j] if m==0 else "Plantea la pregunta: "+a[3]+" Pide explicar su respuesta con palabras propias. Adapta la orientación a su tratamiento."])
    if m==0:slides.append(["Decisiones cotidianas","Compara dos productos de uso habitual y reconoce qué alimentos contienen carbohidratos en una comida.","Comprender los alimentos te permite elegir con mayor libertad.","Usa envases reales y porciones habituales; no hagas ajustes de insulina."])
    slides.append(["Mi compromiso","¿Qué aprendí? ¿Qué acción concreta puedo practicar antes de nuestra próxima sesión?","Aprender a cuidarte no requiere hacerlo todo a la vez.","Usa enseñanza de retorno. Acuerda una acción realista y revisa en la próxima consulta."])
    return view("""<div class="actionrow"><a class="btn alt" href="/panel">Volver</a><button class="btn" onclick="document.getElementById('slide').requestFullscreen?.()">Pantalla completa</button><button class="btn alt" onclick="document.getElementById('notes').hidden=!document.getElementById('notes').hidden">Notas docentes</button></div><section class="card slides" id="slide"><p class="eyebrow" id="num"></p><h2 id="title"></h2><p id="body"></p><div id="visual"></div><p class="bubble" id="quote"></p><aside id="notes" hidden></aside><div class="actionrow"><button class="btn alt" onclick="go(-1)">Anterior</button><button class="btn" onclick="go(1)">Siguiente</button></div></section><small>Comparte únicamente la ventana de presentación en Zoom. Las notas se ocultan al cambiar de diapositiva y en pantalla completa. {% if m>0 %}Contenido preliminar: revisar antes de impartir.{% endif %}</small><script>const slides={{slides|tojson}},m={{m}},visuals=["<div class=\"teaching-grid\"><div>¿Qué sueles comer?</div><div>¿Qué te preocupa?</div><div>¿Qué te gustaría aprender?</div></div>","<div class=\"teaching-grid\"><div>🍞<br>Alimentos</div><div>💧<br>Glucosa en sangre</div><div>⚡<br>Energía</div></div>","<div class=\"teaching-grid\"><div>🍽️<br>Comer</div><div>⚡<br>Energía</div><div>💙<br>Cuidar el cuerpo</div></div>","<div class=\"teaching-grid\"><div>Carbohidratos · energía</div><div>Proteínas · reparación</div><div>Grasas · energía</div><div>Vitaminas · funciones</div><div>Minerales · funciones</div><div>Agua · hidratación</div></div>","<div class=\"teaching-grid\"><div>🥦 Verduras</div><div>🍎 Frutas</div><div>🌽 Cereales y tubérculos</div><div>🫘 Leguminosas</div><div>🥛 Leches</div><div>🥚 Origen animal</div><div>🥑 Aceites y grasas</div><div>🍯 Azúcares</div></div>","<div class=\"teaching-grid\"><div>Frutas</div><div>Cereales y tubérculos</div><div>Leguminosas</div><div>Leches</div><div>Azúcares</div><div>Verduras</div></div>","<div class=\"teaching-grid\"><div>🍊 Fruta entera</div><div>🫘 Leguminosas</div><div>🥦 Verduras</div></div>","<div class=\"teaching-grid\"><div>🥑 Aguacate</div><div>🫒 Aceites vegetales</div><div>🐟 Pescado</div></div>","<div class=\"teaching-grid\"><div>Completa</div><div>Equilibrada</div><div>Suficiente</div><div>Variada</div><div>Adecuada</div><div>Segura</div></div>","<div class=\"teaching-grid\"><div>½ taza · 120 ml</div><div>1 taza · 240 ml</div><div>1 cucharadita · 5 ml</div><div>1 cucharada · 15 ml</div></div>","<div class=\"teaching-grid\"><div>☀️ Mi rutina</div><div>🕒 Mis horarios</div><div>💊 Mi tratamiento</div></div>","<div class=\"teaching-grid\"><div>💧 Agua simple</div><div>🍯 Azúcar y miel</div><div>Endulzantes opcionales</div></div>","<div class=\"seals\"><div class=\"seal\">EXCESO<br>CALORÍAS</div><div class=\"seal\">EXCESO<br>AZÚCARES</div><div class=\"seal\">EXCESO<br>SODIO</div><div class=\"seal\">EXCESO<br>GRASAS SATURADAS</div><div class=\"seal\">EXCESO<br>GRASAS TRANS</div></div>","<div class=\"label\"><b>Yogur natural · ejemplo por 100 g</b><div>Hidratos de carbono disponibles <b>5 g</b></div><div>Azúcares añadidos <b>0 g</b></div><div>Fibra <b>0 g</b></div></div>","<div class=\"teaching-grid\"><div>Reconocer</div><div>Medir</div><div>Comparar</div></div>","<div class=\"teaching-grid\"><div>Lo que aprendí</div><div>Lo que practicaré</div><div>Lo que preguntaré</div></div>"];let n=0;function draw(){let a=slides[n];document.getElementById('num').textContent='CLASE · '+(n+1)+' / '+slides.length;for(const [id,j] of [['title',0],['body',1],['quote',2],['notes',3]])document.getElementById(id).textContent=a[j];document.getElementById('notes').hidden=true;document.getElementById('visual').innerHTML=m===0?(visuals[n]||''):m===7&&n===1?'<div class="plate"></div><p style="text-align:center;font-size:15px">½ verduras · ¼ proteína · ¼ carbohidratos</p>':''}function go(x){n=Math.max(0,Math.min(slides.length-1,n+x));draw()}addEventListener('keydown',e=>{if(e.key==='ArrowRight')go(1);if(e.key==='ArrowLeft')go(-1)});draw()</script>""",slides=slides,m=m)
@app.post("/salir")
def logout():
    check();session.clear();return redirect("/")
@app.get("/health")
def health():return "ok"
