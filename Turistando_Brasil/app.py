from flask import Flask, render_template, request, session, redirect, url_for, flash, jsonify, abort
import os, re, sqlite3, unicodedata, json, time, logging
import urllib.request, urllib.error, urllib.parse
from werkzeug.security import generate_password_hash, check_password_hash
from pontos_famosos import FAMOSOS_LISTA

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'turistando.db')
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'troque-esta-chave-local-turistando-brasil')
app.config.update(
    SESSION_COOKIE_SAMESITE='Lax',      # evita que outros sites enviem formulários em nome do usuário
    SESSION_COOKIE_HTTPONLY=True,
    MAX_CONTENT_LENGTH=64 * 1024,
)

ESTADOS = {
    'AC': 'Acre', 'AL': 'Alagoas', 'AP': 'Amapá', 'AM': 'Amazonas', 'BA': 'Bahia', 'CE': 'Ceará',
    'DF': 'Distrito Federal', 'ES': 'Espírito Santo', 'GO': 'Goiás', 'MA': 'Maranhão',
    'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul', 'MG': 'Minas Gerais', 'PA': 'Pará',
    'PB': 'Paraíba', 'PR': 'Paraná', 'PE': 'Pernambuco', 'PI': 'Piauí', 'RJ': 'Rio de Janeiro',
    'RN': 'Rio Grande do Norte', 'RS': 'Rio Grande do Sul', 'RO': 'Rondônia', 'RR': 'Roraima',
    'SC': 'Santa Catarina', 'SP': 'São Paulo', 'SE': 'Sergipe', 'TO': 'Tocantins',
}


# ---------- Normalização (mesma regra do main.js: sem acento, minúsculo, só letras/números) ----------
def norm(texto):
    t = unicodedata.normalize('NFD', str(texto or ''))
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


def uf_de(estado):
    """Aceita 'SP', 'sp' ou 'São Paulo' e devolve a sigla (ou None)."""
    e = (estado or '').strip()
    if e.upper() in ESTADOS:
        return e.upper()
    n = norm(e)
    for uf, nome in ESTADOS.items():
        if norm(nome) == n:
            return uf
    return None


def estado_nome(estado):
    uf = uf_de(estado)
    return ESTADOS[uf] if uf else (estado or '').strip()


def chave_local(cidade, estado):
    return f"{norm(cidade)}|{norm(estado_nome(estado))}"


def chave_ponto(nome, cidade, estado):
    return f"{norm(nome)}|{chave_local(cidade, estado)}"


FAMOSOS = {(norm(c), uf): itens for c, uf, itens in FAMOSOS_LISTA}


# ---------- Banco de dados ----------
def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    return con


def inserir_ponto(con, nome, cidade, estado, descricao, status, origem, criado_por=None):
    estado = estado_nome(estado)
    cur = con.execute(
        'INSERT INTO pontos(nome,cidade,estado,descricao,status,origem,criado_por,chave,local_chave) VALUES(?,?,?,?,?,?,?,?,?)',
        (nome, cidade, estado, descricao, status, origem, criado_por,
         chave_ponto(nome, cidade, estado), chave_local(cidade, estado)))
    return cur.lastrowid


def migrar(con):
    """Atualiza bancos criados por versões anteriores sem perder nenhum dado."""
    cols = {r['name'] for r in con.execute('PRAGMA table_info(pontos)')}
    for col, ddl in (('origem', "TEXT NOT NULL DEFAULT 'comunidade'"), ('chave', 'TEXT'), ('local_chave', 'TEXT')):
        if col not in cols:
            con.execute(f'ALTER TABLE pontos ADD COLUMN {col} {ddl}')
    # pontos sem autor são os do catálogo (iniciais ou criados ao avaliar); os demais vieram da comunidade
    con.execute("UPDATE pontos SET origem='catalogo' WHERE criado_por IS NULL")
    for r in con.execute('SELECT id,nome,cidade,estado FROM pontos WHERE chave IS NULL OR local_chave IS NULL').fetchall():
        con.execute('UPDATE pontos SET estado=?, chave=?, local_chave=? WHERE id=?',
                    (estado_nome(r['estado']), chave_ponto(r['nome'], r['cidade'], r['estado']),
                     chave_local(r['cidade'], r['estado']), r['id']))
    con.execute('CREATE INDEX IF NOT EXISTS idx_pontos_local ON pontos(local_chave)')
    try:  # um único ponto de catálogo por nome+cidade
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_pontos_catalogo ON pontos(chave) WHERE origem='catalogo'")
    except sqlite3.DatabaseError:
        pass


def init_db():
    con = db()
    con.executescript('''
    CREATE TABLE IF NOT EXISTS usuarios(id INTEGER PRIMARY KEY AUTOINCREMENT,nome TEXT NOT NULL,email TEXT NOT NULL UNIQUE,senha_hash TEXT NOT NULL,perfil TEXT NOT NULL DEFAULT 'usuario');
    CREATE TABLE IF NOT EXISTS pontos(id INTEGER PRIMARY KEY AUTOINCREMENT,nome TEXT NOT NULL,cidade TEXT NOT NULL,estado TEXT NOT NULL,descricao TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pendente', criado_por INTEGER, origem TEXT NOT NULL DEFAULT 'comunidade', chave TEXT, local_chave TEXT, FOREIGN KEY(criado_por) REFERENCES usuarios(id));
    CREATE TABLE IF NOT EXISTS avaliacoes(id INTEGER PRIMARY KEY AUTOINCREMENT,ponto_id INTEGER NOT NULL,usuario_id INTEGER NOT NULL,nota REAL NOT NULL,comentario TEXT NOT NULL, UNIQUE(ponto_id,usuario_id), FOREIGN KEY(ponto_id) REFERENCES pontos(id),FOREIGN KEY(usuario_id) REFERENCES usuarios(id));
    ''')
    migrar(con)

    # pontos iniciais já aprovados e avaliações demonstrativas (não são avaliações reais)
    for nome, cidade, estado, descricao in [
            ('Jardim Botânico', 'Bauru', 'São Paulo', 'Uma opção para apreciar a natureza e passear ao ar livre.'),
            ('Parque Vitória Régia', 'Bauru', 'São Paulo', 'Espaço público conhecido por receber visitantes e eventos.')]:
        if not con.execute('SELECT id FROM pontos WHERE chave=?', (chave_ponto(nome, cidade, estado),)).fetchone():
            inserir_ponto(con, nome, cidade, estado, descricao, 'aprovado', 'catalogo')

    # usuários-demo para avaliações (não podem entrar no site)
    demos = [('Ana Paula', 'ana.demo@turistando.local'), ('Carlos Mendes', 'carlos.demo@turistando.local'),
             ('Juliana Costa', 'juliana.demo@turistando.local'), ('Marcos Oliveira', 'marcos.demo@turistando.local'),
             ('Fernanda Lima', 'fernanda.demo@turistando.local'), ('Rafael Souza', 'rafael.demo@turistando.local')]
    for nome, email in demos:
        if not con.execute('SELECT id FROM usuarios WHERE email=?', (email,)).fetchone():
            con.execute('INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(?,?,?,?)',
                        (nome, email, generate_password_hash(os.urandom(16).hex()), 'demo'))
    seeds = [
        ('Jardim Botânico', [('ana.demo@turistando.local', 4, 'Um lugar tranquilo e muito agradável para caminhar.'),
                             ('carlos.demo@turistando.local', 4.5, 'Ótimo contato com a natureza, vale a visita.'),
                             ('juliana.demo@turistando.local', 5, 'Adorei conhecer! Um passeio maravilhoso.')]),
        ('Parque Vitória Régia', [('marcos.demo@turistando.local', 4, 'Bom lugar para relaxar e passear.'),
                                  ('fernanda.demo@turistando.local', 4.5, 'Uma área bonita, ótima para aproveitar o fim de tarde.'),
                                  ('rafael.demo@turistando.local', 5, 'Um dos lugares que mais gostei de conhecer em Bauru!')]),
    ]
    for ponto, items in seeds:
        pid = con.execute('SELECT id FROM pontos WHERE chave=?', (chave_ponto(ponto, 'Bauru', 'São Paulo'),)).fetchone()['id']
        for email, nota, coment in items:
            uid = con.execute('SELECT id FROM usuarios WHERE email=?', (email,)).fetchone()['id']
            if not con.execute('SELECT id FROM avaliacoes WHERE ponto_id=? AND usuario_id=?', (pid, uid)).fetchone():
                con.execute('INSERT INTO avaliacoes(ponto_id,usuario_id,nota,comentario) VALUES(?,?,?,?)', (pid, uid, nota, coment))

    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@turistandobrasil.local').lower()
    admin_password = os.environ.get('ADMIN_PASSWORD', 'Admin123!')
    if not con.execute('SELECT id FROM usuarios WHERE email=?', (admin_email,)).fetchone():
        con.execute('INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(?,?,?,?)',
                    ('Administrador', admin_email, generate_password_hash(admin_password), 'admin'))
    con.commit()
    con.close()


init_db()


# ---------- Funções de apoio ----------
SQL_PONTOS = '''SELECT p.id, p.nome, p.descricao, p.origem, p.status,
    (SELECT ROUND(AVG(nota),1) FROM avaliacoes WHERE ponto_id=p.id) AS media,
    (SELECT COUNT(*) FROM avaliacoes WHERE ponto_id=p.id) AS total,
    EXISTS(SELECT 1 FROM avaliacoes a JOIN usuarios u ON u.id=a.usuario_id
           WHERE a.ponto_id=p.id AND u.perfil='demo') AS demo
    FROM pontos p '''


def ponto_dict(r):
    return {'id': r['id'], 'nome': r['nome'], 'descricao': r['descricao'], 'status': r['status'],
            'origem': r['origem'], 'media': r['media'], 'total': r['total'], 'demo': bool(r['demo'])}


def texto(dados, campo):
    v = dados.get(campo)
    return str(v).strip() if v is not None else ''


def dados_da_requisicao():
    return request.get_json(silent=True) or request.form


def salvar_avaliacao(con, ponto_id, usuario_id, nota, comentario):
    con.execute('''INSERT INTO avaliacoes(ponto_id,usuario_id,nota,comentario) VALUES(?,?,?,?)
                   ON CONFLICT(ponto_id,usuario_id) DO UPDATE SET nota=excluded.nota,comentario=excluded.comentario''',
                (ponto_id, usuario_id, nota, comentario))
    r = con.execute('SELECT ROUND(AVG(nota),1) AS media, COUNT(*) AS total FROM avaliacoes WHERE ponto_id=?', (ponto_id,)).fetchone()
    return r['media'], r['total']


def validar_nota(valor):
    try:
        nota = float(valor)
    except (TypeError, ValueError):
        return None
    return nota if nota in (1, 2, 3, 4, 5) else None


def criar_envio(dados):
    """Valida e grava um ponto enviado por usuário (fica pendente até o admin aprovar)."""
    nome, cidade, estado, descricao = (texto(dados, c) for c in ('nome', 'cidade', 'estado', 'descricao'))
    if not all([nome, cidade, estado, descricao]):
        return False, 'Preencha todos os campos do ponto turístico.', None
    if len(nome) > 120 or len(cidade) > 80 or len(descricao) > 600:
        return False, 'Algum campo está longo demais (nome até 120, cidade até 80, descrição até 600 caracteres).', None
    if len(descricao) < 10:
        return False, 'Descreva o local com pelo menos 10 caracteres.', None
    uf = uf_de(estado)
    if not uf:
        return False, 'Estado não reconhecido. Use a sigla (ex.: SP) ou o nome completo.', None
    con = db()
    try:
        pendentes = con.execute("SELECT COUNT(*) FROM pontos WHERE criado_por=? AND status='pendente'", (session['usuario_id'],)).fetchone()[0]
        if pendentes >= 10:
            return False, 'Você já tem 10 envios aguardando aprovação. Aguarde a análise antes de enviar mais.', None
        existente = con.execute("SELECT status FROM pontos WHERE chave=? AND status IN ('aprovado','pendente') LIMIT 1",
                                (chave_ponto(nome, cidade, uf),)).fetchone()
        if existente:
            if existente['status'] == 'pendente':
                return False, 'Este local já foi enviado e está aguardando aprovação.', None
            return False, 'Este local já está cadastrado! Procure por ele na cidade e deixe sua avaliação.', None
        pid = inserir_ponto(con, nome, cidade, uf, descricao, 'pendente', 'comunidade', session['usuario_id'])
        con.commit()
    finally:
        con.close()
    ponto = {'id': pid, 'nome': nome, 'descricao': descricao, 'status': 'pendente', 'origem': 'comunidade',
             'media': None, 'total': 0, 'demo': False, 'cidade': cidade, 'estado': ESTADOS[uf], 'uf': uf}
    return True, 'Ponto enviado! Ele aparecerá para todos assim que o administrador aprovar.', ponto


@app.before_request
def sessao_valida():
    """Se o banco foi recriado (ou o usuário apagado), o cookie antigo aponta para um usuário que não existe mais.
    Sem isso, avaliar/enviar falha com 'FOREIGN KEY constraint failed'. Aqui a sessão velha é descartada."""
    if request.endpoint == 'static' or 'usuario_id' not in session:
        return
    con = db()
    try:
        u = con.execute('SELECT perfil FROM usuarios WHERE id=?', (session['usuario_id'],)).fetchone()
    finally:
        con.close()
    if not u or u['perfil'] == 'demo':
        session.clear()


# ---------- Páginas ----------
@app.route('/')
def inicio():
    meus = []
    if 'usuario_id' in session:
        con = db()
        meus = con.execute('SELECT nome,cidade,estado,status FROM pontos WHERE criado_por=? ORDER BY id DESC', (session['usuario_id'],)).fetchall()
        con.close()
    return render_template('inicio.html', logado='usuario_id' in session, usuario=session.get('nome'),
                           perfil=session.get('perfil'), meus_pontos=meus)


@app.route('/login')
def login():
    return render_template('login.html')


@app.route('/cadastro', methods=['POST'])
def cadastrar_usuario():
    nome = request.form.get('nome', '').strip(); email = request.form.get('email', '').strip().lower(); senha = request.form.get('senha', '')
    if not nome or not email or len(senha) < 8:
        flash('Informe nome, e-mail válido e senha de pelo menos 8 caracteres.', 'erro'); return redirect(url_for('login'))
    con = db()
    try:
        con.execute('INSERT INTO usuarios(nome,email,senha_hash,perfil) VALUES(?,?,?,?)', (nome, email, generate_password_hash(senha), 'usuario')); con.commit()
        flash('Conta criada! Entre com seus dados.', 'sucesso')
    except sqlite3.IntegrityError:
        flash('Este e-mail já está cadastrado.', 'erro')
    finally:
        con.close()
    return redirect(url_for('login'))


@app.route('/entrar', methods=['POST'])
def entrar():
    email = request.form.get('email', '').strip().lower(); senha = request.form.get('senha', '')
    con = db(); u = con.execute('SELECT * FROM usuarios WHERE email=?', (email,)).fetchone(); con.close()
    if not u or u['perfil'] == 'demo' or not check_password_hash(u['senha_hash'], senha):
        flash('E-mail ou senha incorretos.', 'erro'); return redirect(url_for('login'))
    session.clear(); session['usuario_id'] = u['id']; session['nome'] = u['nome']; session['perfil'] = u['perfil']
    return redirect(url_for('admin') if u['perfil'] == 'admin' else url_for('inicio'))


@app.route('/sair', methods=['POST'])
def sair():
    session.clear(); return redirect(url_for('inicio'))


# ---------- API usada pelo mapa/cartões ----------
@app.get('/api/cidade')
def api_cidade():
    """Tudo o que o site sabe sobre uma cidade: famosos (curadoria), comunidade e notas por nome."""
    cidade = request.args.get('cidade', '').strip(); estado = request.args.get('estado', '').strip()
    if not cidade or not estado:
        return jsonify(erro='Informe cidade e estado.'), 400
    con = db()
    rows = con.execute(SQL_PONTOS + " WHERE p.local_chave=? AND (p.status='aprovado' OR (p.status='pendente' AND p.criado_por=?))",
                       (chave_local(cidade, estado), session.get('usuario_id') or -1)).fetchall()
    con.close()
    por_nome = {norm(r['nome']): ponto_dict(r) for r in rows}
    famosos = [dict(f, ponto=por_nome.get(norm(f['nome']))) for f in FAMOSOS.get((norm(cidade), uf_de(estado)), [])]
    return jsonify(
        famosos=famosos,
        comunidade=[ponto_dict(r) for r in rows if r['origem'] == 'comunidade'],
        notas={k: v for k, v in por_nome.items() if v['status'] == 'aprovado'},
    )


@app.post('/api/avaliar')
def api_avaliar():
    """Salva (ou atualiza) a avaliação do usuário. Se o local ainda não existir no banco, ele é criado."""
    if 'usuario_id' not in session:
        return jsonify(ok=False, erro='Entre em sua conta para avaliar.', login=True), 401
    d = dados_da_requisicao()
    nota = validar_nota(d.get('nota')); comentario = texto(d, 'comentario')
    if nota is None:
        return jsonify(ok=False, erro='Escolha de 1 a 5 estrelas.'), 400
    if not comentario:
        return jsonify(ok=False, erro='Escreva um comentário sobre o local.'), 400
    if len(comentario) > 1000:
        return jsonify(ok=False, erro='O comentário pode ter até 1000 caracteres.'), 400
    con = db()
    try:
        ponto_id = None
        if d.get('ponto_id') not in (None, ''):
            try:
                row = con.execute("SELECT id FROM pontos WHERE id=? AND status='aprovado'", (int(d.get('ponto_id')),)).fetchone()
            except (TypeError, ValueError):
                row = None
            if not row:
                return jsonify(ok=False, erro='Ponto turístico indisponível.'), 404
            ponto_id = row['id']
        else:
            nome, cidade, estado = texto(d, 'nome'), texto(d, 'cidade'), texto(d, 'estado')
            if not (nome and cidade and estado) or len(nome) > 120 or len(cidade) > 80 or len(estado) > 40:
                return jsonify(ok=False, erro='Dados do local inválidos.'), 400
            chave = chave_ponto(nome, cidade, estado)
            row = con.execute("SELECT id FROM pontos WHERE chave=? AND status='aprovado'", (chave,)).fetchone()
            if row:
                ponto_id = row['id']
            else:
                descricao = texto(d, 'descricao')[:300] or 'Local avaliado pela comunidade.'
                try:
                    ponto_id = inserir_ponto(con, nome, cidade, estado, descricao, 'aprovado', 'catalogo')
                except sqlite3.IntegrityError:  # outra pessoa criou ao mesmo tempo
                    ponto_id = con.execute("SELECT id FROM pontos WHERE chave=? AND origem='catalogo'", (chave,)).fetchone()['id']
        media, total = salvar_avaliacao(con, ponto_id, session['usuario_id'], nota, comentario)
        con.commit()
    finally:
        con.close()
    return jsonify(ok=True, ponto_id=ponto_id, media=media, total=total, mensagem='Avaliação salva!')


@app.post('/api/enviar-ponto')
def api_enviar_ponto():
    if 'usuario_id' not in session:
        return jsonify(ok=False, erro='Entre em sua conta para enviar um ponto turístico.', login=True), 401
    ok, mensagem, ponto = criar_envio(dados_da_requisicao())
    if not ok:
        return jsonify(ok=False, erro=mensagem), 400
    return jsonify(ok=True, mensagem=mensagem, ponto=ponto)


# ---------- Versões sem JavaScript (continuam funcionando) ----------
@app.route('/enviar-ponto', methods=['POST'])
def enviar_ponto():
    if 'usuario_id' not in session:
        flash('Entre em sua conta para enviar um ponto turístico.', 'erro'); return redirect(url_for('login'))
    ok, mensagem, _ = criar_envio(request.form)
    flash(mensagem, 'sucesso' if ok else 'erro')
    return redirect(url_for('inicio') + '#enviar')


@app.route('/avaliar/<int:ponto_id>', methods=['POST'])
def avaliar(ponto_id):
    if 'usuario_id' not in session:
        flash('Entre em sua conta para avaliar.', 'erro'); return redirect(url_for('login'))
    nota = validar_nota(request.form.get('nota', '')); comentario = request.form.get('comentario', '').strip()[:1000]
    if nota is None or not comentario:
        flash('Escolha uma nota válida e escreva um comentário.', 'erro'); return redirect(url_for('inicio'))
    con = db()
    if not con.execute("SELECT id FROM pontos WHERE id=? AND status='aprovado'", (ponto_id,)).fetchone():
        con.close(); flash('Ponto turístico indisponível.', 'erro'); return redirect(url_for('inicio'))
    salvar_avaliacao(con, ponto_id, session['usuario_id'], nota, comentario); con.commit(); con.close()
    flash('Avaliação salva!', 'sucesso')
    return redirect(url_for('avaliacoes', ponto_id=ponto_id))



# ---------- Google Places (nome + foto das atrações) ----------
# Defina a chave antes de rodar:  set GOOGLE_PLACES_API_KEY=sua_chave   (Windows)
#                                 export GOOGLE_PLACES_API_KEY=sua_chave (Linux/Mac)
# Ative a "Places API (New)" no Google Cloud. A chave fica só no servidor.
GOOGLE_KEY = os.environ.get('GOOGLE_PLACES_API_KEY', '').strip()
_cache_google = {}          # cache curto em memória, só para economizar chamadas
CACHE_SEGUNDOS = 6 * 3600
REGEX_FOTO = re.compile(r'^places/[A-Za-z0-9_-]+/photos/[A-Za-z0-9_-]+$')


def _google(url, corpo=None, cabecalhos=None, timeout=10):
    req = urllib.request.Request(url, data=corpo, headers=cabecalhos or {}, method='POST' if corpo else 'GET')
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


@app.get('/api/google-pontos')
def api_google_pontos():
    cidade = request.args.get('cidade', '').strip(); estado = request.args.get('estado', '').strip()
    if not cidade or not estado:
        return jsonify(ok=False, itens=[], erro='Informe cidade e estado.'), 400
    if not GOOGLE_KEY:
        return jsonify(ok=False, itens=[], motivo='sem_chave')
    nome_estado = estado_nome(estado)
    chave = chave_local(cidade, estado)
    hit = _cache_google.get(chave)
    if hit and time.time() - hit[0] < CACHE_SEGUNDOS:
        return jsonify(ok=True, itens=hit[1])
    try:
        dados = _google(
            'https://places.googleapis.com/v1/places:searchText',
            json.dumps({'textQuery': f'pontos turísticos em {cidade}, {nome_estado}, Brasil',
                        'languageCode': 'pt-BR', 'regionCode': 'BR', 'pageSize': 12}).encode('utf-8'),
            {'Content-Type': 'application/json', 'X-Goog-Api-Key': GOOGLE_KEY,
             'X-Goog-FieldMask': 'places.id,places.displayName,places.location,places.rating,'
                                 'places.userRatingCount,places.photos,places.primaryTypeDisplayName,places.googleMapsUri'})
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        app.logger.warning('Google Places falhou: %s', e)
        return jsonify(ok=False, itens=[], motivo='falha_google')
    itens = []
    for p in dados.get('places', []):
        nome = (p.get('displayName') or {}).get('text')
        if not nome:
            continue
        fotos = p.get('photos') or []
        loc = p.get('location') or {}
        autor = ''
        if fotos and fotos[0].get('authorAttributions'):
            autor = fotos[0]['authorAttributions'][0].get('displayName', '')
        itens.append({
            'nome': nome, 'place_id': p.get('id'), 'lat': loc.get('latitude'), 'lon': loc.get('longitude'),
            'nota': p.get('rating'), 'total': p.get('userRatingCount'),
            'categoria': (p.get('primaryTypeDisplayName') or {}).get('text') or 'ponto turístico',
            'link': p.get('googleMapsUri'),
            'foto': ('/api/google-foto?ref=' + urllib.parse.quote(fotos[0]['name'], safe='')) if fotos else None,
            'foto_autor': autor,
        })
    _cache_google[chave] = (time.time(), itens)
    return jsonify(ok=True, itens=itens)


@app.get('/api/google-foto')
def api_google_foto():
    """Entrega a foto do Google sem expor a chave: valida a referência e redireciona para a imagem."""
    ref = request.args.get('ref', '')
    if not GOOGLE_KEY or not REGEX_FOTO.match(ref):
        abort(404)
    hit = _cache_google.get('foto:' + ref)
    if hit and time.time() - hit[0] < 3600:
        return redirect(hit[1])
    try:
        d = _google(f'https://places.googleapis.com/v1/{ref}/media?maxWidthPx=800&skipHttpRedirect=true&key={GOOGLE_KEY}')
        uri = d.get('photoUri')
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        app.logger.warning('Foto do Google falhou: %s', e)
        uri = None
    if not uri:
        abort(404)
    _cache_google['foto:' + ref] = (time.time(), uri)
    return redirect(uri)


# ---------- Erros sempre em JSON nas rotas /api (o site mostra a mensagem real) ----------
@app.errorhandler(Exception)
def erro_geral(e):
    from werkzeug.exceptions import HTTPException
    if request.path.startswith('/api/'):
        if isinstance(e, HTTPException):
            return jsonify(ok=False, erro=f'{e.code} {e.name}'), e.code
        app.logger.exception('Erro em %s', request.path)
        return jsonify(ok=False, erro=f'Erro interno do servidor ({type(e).__name__}: {e}). Veja o terminal onde o app.py roda.'), 500
    if isinstance(e, HTTPException):
        return e
    raise e


# ---------- Administração ----------
@app.route('/admin')
def admin():
    if session.get('perfil') != 'admin':
        flash('Área exclusiva do administrador.', 'erro'); return redirect(url_for('login'))
    con = db()
    pendentes = con.execute("SELECT pontos.*,usuarios.nome AS autor FROM pontos LEFT JOIN usuarios ON usuarios.id=pontos.criado_por WHERE status='pendente' ORDER BY pontos.id DESC").fetchall()
    aprovados = con.execute("SELECT * FROM pontos WHERE status='aprovado' AND origem='comunidade' ORDER BY cidade,nome").fetchall()
    con.close()
    return render_template('admin.html', pendentes=pendentes, aprovados=aprovados)


@app.route('/admin/ponto/<int:ponto_id>/<acao>', methods=['POST'])
def moderar(ponto_id, acao):
    if session.get('perfil') != 'admin':
        return redirect(url_for('login'))
    if acao not in ['aprovar', 'rejeitar']:
        return redirect(url_for('admin'))
    con = db()
    con.execute('UPDATE pontos SET status=? WHERE id=?', ('aprovado' if acao == 'aprovar' else 'rejeitado', ponto_id))
    con.commit(); con.close()
    flash('Ponto atualizado.', 'sucesso')
    return redirect(url_for('admin'))


@app.route('/avaliacoes/<int:ponto_id>')
def avaliacoes(ponto_id):
    con = db()
    ponto = con.execute("SELECT * FROM pontos WHERE id=? AND status='aprovado'", (ponto_id,)).fetchone()
    if not ponto:
        con.close(); abort(404)
    rows = con.execute('SELECT avaliacoes.*,usuarios.nome FROM avaliacoes JOIN usuarios ON usuarios.id=avaliacoes.usuario_id WHERE ponto_id=? ORDER BY avaliacoes.id DESC', (ponto_id,)).fetchall()
    con.close()
    return render_template('avaliacoes.html', avaliacoes=rows, ponto=ponto)


if __name__ == '__main__':
    app.run(debug=False)
