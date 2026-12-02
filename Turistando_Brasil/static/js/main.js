// Turistando Brasil: mapa, pontos famosos, atrações, avaliações e envio de pontos
const USER = window.TURISTANDO || { logado: false };
// Toda consulta tem limite de tempo: se um serviço externo (Overpass, Wikipédia...) não responder, a busca segue sem ele
(() => {
    const original = window.fetch.bind(window);
    window.fetch = (url, opcoes = {}) => {
        if (opcoes.signal) return original(url, opcoes);
        const ms = String(url).includes('overpass') ? 30000 : 15000;
        const ctl = new AbortController();
        const t = setTimeout(() => ctl.abort(), ms);
        return original(url, { ...opcoes, signal: ctl.signal }).finally(() => clearTimeout(t));
    };
})();

const SEM_FOTO = '/static/img/sem-foto.svg';
const CENTRO_BAURU = [-22.3145, -49.0587];

const mapa = L.map('mapa').setView(CENTRO_BAURU, 12);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'
}).addTo(mapa);

const icone = L.icon({
    iconUrl: '/static/img/marker-icon.png', shadowUrl: '/static/img/marker-shadow.png',
    iconSize: [25, 41], iconAnchor: [12, 41], shadowSize: [41, 41]
});
let marcadorCidade = null;
let marcadoresAtracoes = [];
let renderId = 0;     // identifica a busca mais recente (ignora respostas antigas)
let vista = null;     // cidade exibida no momento
let buscaId = 0;      // identifica o clique mais recente em "Selecionar destino"

const seletorEstado = document.querySelector('#estado');
const seletorCidade = document.querySelector('#cidade');
const aviso = document.querySelector('#mensagem-busca');
const botaoBuscar = document.querySelector('#buscar');
const tituloDestinos = document.querySelector('#titulo-destinos');
const subtituloDestinos = document.querySelector('#subtitulo-destinos');
const listaDestinos = document.querySelector('#lista-destinos');

mapa.on('click', (evento) => {
    L.marker(evento.latlng, { icon: icone }).addTo(mapa)
      .bindPopup('Local marcado por você').openPopup();
});

/* ---------- utilidades ---------- */
// Mesma regra de normalização do app.py (sem acento, minúsculo, só letras e números)
function norm(s) {
    return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
}
function textoSeguro(valor) {
    return String(valor || '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function criar(tag, props = {}, filhos = []) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
        if (v === undefined || v === null || v === false) continue;
        if (k === 'text') e.textContent = v;
        else if (k === 'class') e.className = v;
        else e.setAttribute(k, v === true ? '' : v);
    }
    [].concat(filhos).forEach((f) => { if (f) e.append(f); });
    return e;
}
function mostrarAviso(texto, tipo = 'sucesso') {
    const caixa = document.querySelector('#avisos-js');
    const p = criar('p', { class: `aviso ${tipo}`, text: texto });
    caixa.append(p);
    setTimeout(() => p.remove(), 6000);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/* ---------- estados e cidades (IBGE) ---------- */
async function carregarEstados() {
    try {
        const resposta = await fetch('https://servicodados.ibge.gov.br/api/v1/localidades/estados?orderBy=nome');
        if (!resposta.ok) throw new Error('Falha na consulta de estados');
        const estados = await resposta.json();
        estados.forEach((item) => seletorEstado.add(new Option(item.nome, item.sigla)));
    } catch (erro) {
        aviso.textContent = 'Não foi possível carregar os estados. Verifique sua conexão e atualize.';
        console.error(erro);
    }
}

seletorEstado.addEventListener('change', async () => {
    const uf = seletorEstado.value;
    seletorCidade.replaceChildren(new Option('Selecione uma cidade', ''));
    seletorCidade.disabled = true;
    aviso.textContent = '';
    if (!uf) return;
    try {
        const resposta = await fetch(`https://servicodados.ibge.gov.br/api/v1/localidades/estados/${encodeURIComponent(uf)}/municipios`);
        if (!resposta.ok) throw new Error('Falha na consulta de cidades');
        const cidades = await resposta.json();
        if (seletorEstado.value !== uf) return;
        cidades.forEach((item) => seletorCidade.add(new Option(item.nome, item.id)));
        seletorCidade.disabled = false;
    } catch (erro) {
        aviso.textContent = 'Não foi possível carregar as cidades deste estado.';
        console.error(erro);
    }
});

/* ---------- marcadores e geocodificação ---------- */
function limparMarcadoresAtracoes() {
    marcadoresAtracoes.forEach((m) => mapa.removeLayer(m));
    marcadoresAtracoes = [];
}
function adicionarMarcador(d) {
    if (d.marker || d.lat == null || d.token !== renderId) return;   // ignora respostas de buscas antigas
    d.marker = L.marker([d.lat, d.lon], { icon: icone }).addTo(mapa).bindPopup(
        `<strong>${textoSeguro(d.nome)}</strong><br>${textoSeguro(d.categoria || 'Ponto turístico')}<br>${textoSeguro(d.cidade)} - ${textoSeguro(d.estadoNome)}`);
    marcadoresAtracoes.push(d.marker);
}
// O Nominatim pede no máximo 1 consulta por segundo, então as consultas entram numa fila.
let filaGeo = Promise.resolve();
function geocodificar(d) {
    const tarefa = filaGeo.then(async () => {
        try {
            const termo = `${d.busca || d.nome}, ${d.cidade}, ${d.estadoNome}, Brasil`;
            let url = `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${encodeURIComponent(termo)}`;
            if (d.centro) {
                const [la, lo] = d.centro;   // procura só perto da cidade, para não achar um homônimo distante
                url += `&viewbox=${lo - 0.3},${la + 0.3},${lo + 0.3},${la - 0.3}&bounded=1`;
            }
            const resp = await fetch(url);
            if (!resp.ok) return null;
            const res = await resp.json();
            return res.length ? [Number(res[0].lat), Number(res[0].lon)] : null;
        } catch (e) { console.warn('Geocodificação indisponível', e); return null; }
    });
    filaGeo = tarefa.then(() => sleep(1100));
    return tarefa;
}
async function localizarNoMapa(d) {
    if (d.token !== renderId) return;   // a cidade já mudou
    if (d.lat == null && d.geo) {
        const c = await geocodificar(d);
        if (c) { d.lat = c[0]; d.lon = c[1]; }
        d.geo = false;
    }
    if (d.lat != null) adicionarMarcador(d);
}
async function focarCard(d) {
    await localizarNoMapa(d);
    if (d.lat == null || !d.marker) { aviso.textContent = `Não encontramos ${d.nome} no mapa.`; return; }
    mapa.setView([d.lat, d.lon], 16);
    d.marker.openPopup();
}

/* ---------- fotos ---------- */
const GENERICAS = new Set(['parque','praca','igreja','museu','catedral','centro','historico','rua','avenida','largo','jardim','casa','capela','monumento','memorial','mirante','teatro','estacao','mercado','praia','fazenda','sitio','lago','bosque','cachoeira','santuario','basilica','palacio','forte','fortaleza','ilha','pico','morro','serra','de','da','do','das','dos','e']);
async function buscarFotoCommons(nome, cidade) {
    // Imagem relacionada no Wikimedia Commons (arquivos de licença livre). Só aceita se o título citar o local.
    const tokens = norm(nome).split(' ').filter((t) => t.length > 2 && !GENERICAS.has(t));
    if (!tokens.length) return null;
    const api = `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=${encodeURIComponent(`${nome} ${cidade}`)}&gsrnamespace=6&gsrlimit=8&prop=imageinfo&iiprop=url|mime&iiurlwidth=700&format=json&origin=*`;
    try {
        const resp = await fetch(api);
        if (!resp.ok) return null;
        const data = await resp.json();
        const paginas = Object.values(data.query?.pages || {}).sort((a, b) => (a.index || 0) - (b.index || 0));
        const achada = paginas.find((p) => {
            const info = p.imageinfo?.[0];
            return info && /^image\/(jpeg|png|webp)$/.test(info.mime || '') && tokens.some((t) => norm(p.title).includes(t));
        });
        return achada?.imageinfo?.[0]?.thumburl || achada?.imageinfo?.[0]?.url || null;
    } catch (e) { console.warn('Foto Commons indisponível', e); return null; }
}
const retornos = new WeakMap();
const observador = 'IntersectionObserver' in window ? new IntersectionObserver((entradas, obs) => {
    entradas.forEach((en) => {
        if (!en.isIntersecting) return;
        obs.unobserve(en.target);
        const fn = retornos.get(en.target);
        if (fn) fn();
    });
}, { rootMargin: '200px' }) : null;
function quandoVisivel(elemento, fn) {
    if (!observador) { fn(); return; }
    retornos.set(elemento, fn);
    observador.observe(elemento);
}
function carregarFoto(d, img) {
    img.addEventListener('error', () => { if (!img.src.endsWith(SEM_FOTO)) img.src = SEM_FOTO; });
    if (d.foto) { img.src = d.foto; return; }
    if (d.wikimedia && /^File:/i.test(d.wikimedia)) {
        img.src = `https://commons.wikimedia.org/wiki/Special:FilePath/${encodeURIComponent(d.wikimedia.replace(/^File:/i, ''))}?width=700`;
        return;
    }
    img.src = SEM_FOTO;
    if (d.pendente) return;
    quandoVisivel(img, async () => {
        const url = await buscarFotoCommons(d.nome, d.cidade);
        if (url) img.src = url;
    });
}

/* ---------- cartões ---------- */
function formatarNota(n) { return Number(n).toFixed(1).replace('.', ','); }
function textoResumo(p) {
    if (!p || !p.total) return 'Ainda sem avaliações. Seja a primeira pessoa a avaliar!';
    return `⭐ ${formatarNota(p.media)}/5 · ${p.total} ${p.total === 1 ? 'avaliação' : 'avaliações'}${p.demo ? ' (inclui exemplos demonstrativos)' : ''}`;
}

function criarFormAvaliacao(d, aoSalvar) {
    if (!USER.logado) {
        return criar('p', {}, [criar('a', { href: '/login', text: 'Entre para avaliar este local.' })]);
    }
    let nota = 0;
    const retorno = criar('p', { class: 'retorno', role: 'status' });
    const botoes = [1, 2, 3, 4, 5].map((n) => {
        const b = criar('button', { type: 'button', class: 'estrela', role: 'radio', 'aria-checked': 'false',
                                    'aria-label': `${n} ${n === 1 ? 'estrela' : 'estrelas'}`, text: '★' });
        b.addEventListener('click', () => { nota = n; pintar(n); });
        b.addEventListener('mouseenter', () => pintar(n));
        return b;
    });
    function pintar(n) {
        botoes.forEach((b, i) => { b.classList.toggle('ativa', i < n); b.setAttribute('aria-checked', String(i + 1 === nota)); });
    }
    const grupo = criar('div', { class: 'estrelas-input', role: 'radiogroup', 'aria-label': 'Sua nota' }, botoes);
    grupo.addEventListener('mouseleave', () => pintar(nota));
    const comentario = criar('textarea', { maxlength: 1000, placeholder: 'Conte como foi sua visita', 'aria-label': 'Comentário' });
    const enviar = criar('button', { class: 'acao', type: 'submit', text: 'Enviar avaliação' });
    const form = criar('form', { class: 'form-avaliacao', novalidate: true }, [criar('label', { text: 'Sua nota' }), grupo, comentario, enviar, retorno]);

    function falhar(msg) { retorno.className = 'retorno erro'; retorno.textContent = msg; }
    form.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        if (!nota) return falhar('Escolha de 1 a 5 estrelas.');
        if (!comentario.value.trim()) return falhar('Escreva um comentário sobre o local.');
        enviar.disabled = true; retorno.className = 'retorno'; retorno.textContent = 'Salvando…';
        try {
            const resp = await fetch('/api/avaliar', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ponto_id: d.ponto?.id, nome: d.nome, cidade: d.cidade, estado: d.uf,
                                       descricao: d.descricao || d.categoria || '', nota, comentario: comentario.value.trim() })
            });
            const j = await resp.json().catch(() => ({}));
            if (!resp.ok || !j.ok) throw new Error(j.erro || 'Não foi possível salvar sua avaliação agora.');
            d.ponto = { ...(d.ponto || {}), id: j.ponto_id, media: j.media, total: j.total };
            aoSalvar();
            retorno.className = 'retorno sucesso';
            retorno.textContent = 'Avaliação salva! Obrigado por contribuir. Você pode enviar de novo para alterá-la.';
        } catch (e) { falhar(e.message); }
        finally { enviar.disabled = false; }
    });
    return form;
}

function criarCard(d) {
    const art = criar('article', { class: 'destino' });
    const img = criar('img', { class: 'foto-ponto', alt: `Foto de ${d.nome}, ${d.cidade}`, loading: 'lazy' });
    carregarFoto(d, img);

    const resumo = criar('p', { class: 'resumo-nota' });
    const linkAvaliacoes = criar('a', { class: 'link-atracao', text: 'Ver avaliações', hidden: true });
    function atualizar() {
        const p = d.ponto;
        resumo.textContent = textoResumo(p);
        linkAvaliacoes.hidden = !(p && p.total > 0);
        if (p && p.id) linkAvaliacoes.href = `/avaliacoes/${p.id}`;
    }

    const corpo = criar('div', { class: 'destino-conteudo' });
    if (d.selo) corpo.append(criar('span', { class: `selo ${d.seloTipo || ''}`, text: d.selo }));
    corpo.append(criar('span', { class: 'localizacao', text: `${d.cidade} • ${d.estadoNome}` }), criar('h3', { text: d.nome }));
    if (d.descricao) corpo.append(criar('p', { text: d.descricao }));

    if (d.pendente) {
        corpo.append(criar('p', { class: 'resumo-nota', text: 'Aguardando aprovação do administrador. Depois de publicado, poderá receber avaliações.' }));
    } else {
        atualizar();
        corpo.append(resumo, linkAvaliacoes, criarFormAvaliacao(d, atualizar));
    }
    if (d.link) corpo.append(criar('a', { class: 'link-atracao', href: d.link, target: '_blank', rel: 'noopener noreferrer', text: 'Mais informações' }));
    art.append(img, corpo);

    art.addEventListener('click', (ev) => {
        if (ev.target.closest('a, button, form, textarea, input, select')) return;
        focarCard(d);
    });
    return art;
}

/* ---------- atrações do OpenStreetMap ---------- */
const TURISMO_IGNORADO = new Set(['hotel', 'hostel', 'guest_house', 'motel', 'apartment', 'chalet', 'camp_site', 'caravan_site', 'information', 'picnic_site', 'alpine_hut', 'wilderness_hut']);
const CATEGORIAS = {
    attraction: 'atração turística', museum: 'museu', viewpoint: 'mirante', zoo: 'zoológico', gallery: 'galeria de arte',
    theme_park: 'parque temático', aquarium: 'aquário', artwork: 'obra de arte', park: 'parque', garden: 'jardim',
    nature_reserve: 'reserva natural', arts_centre: 'centro cultural', monument: 'monumento', memorial: 'memorial',
    ruins: 'ruínas', place_of_worship: 'local de culto', theatre: 'teatro', library: 'biblioteca', marketplace: 'mercado', townhall: 'prefeitura', stadium: 'estádio', sports_centre: 'centro esportivo', peak: 'pico', water: 'lago ou açude', beach: 'praia', waterfall: 'cachoeira', spring: 'nascente', cathedral: 'catedral', chapel: 'capela', tower: 'torre', lighthouse: 'farol', obelisk: 'obelisco', castle: 'castelo', church: 'igreja', fort: 'forte', building: 'edifício histórico', archaeological_site: 'sítio arqueológico'
};
function categoriaAtracao(tags) {
    const traduz = (v) => CATEGORIAS[v] || String(v).replaceAll('_', ' ');
    if (tags.tourism) return traduz(tags.tourism);
    if (tags.historic) return tags.historic === 'yes' ? 'local histórico' : traduz(tags.historic);
    if (tags.leisure) return traduz(tags.leisure);
    if (tags.amenity === 'museum') return 'museu';
    if (tags.amenity === 'arts_centre') return 'centro cultural';
    if (tags.amenity) return traduz(tags.amenity);
    if (tags.natural) return traduz(tags.natural);
    if (tags.building && tags.building !== 'yes') return traduz(tags.building);
    if (tags.man_made) return traduz(tags.man_made);
    return 'ponto de interesse';
}
// Quanto mais "notável" o lugar (Wikipédia/Wikidata, patrimônio, site oficial...), maior a pontuação
function pontuacao(tags) {
    let s = 0;
    if (tags.wikipedia) s += 4;
    if (tags.wikidata) s += 3;
    if (tags.wikimedia_commons) s += 1;
    if (tags.heritage) s += 2;
    if (tags.tourism === 'attraction') s += 2;
    if (['museum', 'viewpoint', 'zoo', 'aquarium', 'theme_park', 'gallery'].includes(tags.tourism)) s += 1;
    if (tags.historic) s += 1;
    if (tags.website || tags['contact:website']) s += 1;
    return s;
}
function linkDe(tags) {
    const site = tags.website || tags['contact:website'];
    if (site && /^https?:\/\//i.test(site)) return site;
    const m = tags.wikipedia && tags.wikipedia.match(/^([a-z-]+):(.+)$/);
    if (m) return `https://${m[1]}.wikipedia.org/wiki/${encodeURIComponent(m[2].replace(/ /g, '_'))}`;
    return null;
}
const OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'];
async function buscarAtracoes([lat, lon], amplo = false) {
    // Normal: atrações com nome num raio de 15 km. Amplo (reforço): 30 km e mais tipos de lugar (igrejas, praças, lagos...)
    const filtros = amplo
        ? ['[tourism][name]', '[historic][name]', '[leisure~"park|garden|nature_reserve|stadium|sports_centre"][name]',
           '[amenity~"museum|arts_centre|theatre|place_of_worship|marketplace|library|townhall"][name]',
           '[natural~"peak|water|beach|waterfall|spring"][name]', '[building~"cathedral|church|chapel"][name]',
           '[man_made~"tower|lighthouse|obelisk"][name]']
        : ['[tourism][name]', '[historic][name]', '[leisure~"park|garden|nature_reserve"][name]', '[amenity~"museum|arts_centre"][name]'];
    const raio = amplo ? 30000 : 15000;
    const partes = filtros.flatMap((f) => ['node', 'way', 'relation'].map((t) => `${t}(around:${raio},${lat},${lon})${f};`));
    const query = `[out:json][timeout:25];(${partes.join('')});out center tags ${amplo ? 300 : 500};`;
    for (const url of OVERPASS) {
        try {
            const resposta = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' }, body: 'data=' + encodeURIComponent(query) });
            if (resposta.ok) return (await resposta.json()).elements || [];
        } catch (e) { console.warn('Overpass indisponível:', url, e); }
    }
    throw new Error('Serviço de pontos turísticos indisponível');
}

/* ---------- Wikipédia (nome, resumo e foto, sem chave e sem custo) ---------- */
const WIKI_IGNORAR = /^(bairro|munic[ií]pio|distrito|rodovia|escola|col[eé]gio|aeroporto|povoado|vila|localidade|cidade|esta[cç][aã]o ferrovi|subdistrito|freguesia|comuna)/i;
async function buscarWikipedia([lat, lon], cidade) {
    const url = 'https://pt.wikipedia.org/w/api.php?action=query&format=json&origin=*&generator=geosearch'
        + `&ggscoord=${lat}%7C${lon}&ggsradius=10000&ggslimit=40&ggsnamespace=0`
        + '&prop=pageimages%7Cextracts%7Cdescription%7Ccoordinates&piprop=thumbnail&pithumbsize=700'
        + '&exintro=1&explaintext=1&exsentences=2&exlimit=max&colimit=max';
    try {
        const resp = await fetch(url);
        if (!resp.ok) return [];
        const data = await resp.json();
        const paginas = Object.values(data.query?.pages || {}).sort((a, b) => (a.index || 0) - (b.index || 0));
        const itens = [];
        for (const p of paginas) {
            if (!p.title || norm(p.title) === norm(cidade)) continue;
            if (WIKI_IGNORAR.test(p.description || '')) continue;
            const c = p.coordinates?.[0];
            itens.push({
                nome: p.title, categoria: p.description || 'ponto de interesse',
                descricao: (p.extract || p.description || '').slice(0, 240),
                lat: c ? c.lat : null, lon: c ? c.lon : null,
                foto: p.thumbnail?.source || null,
                link: `https://pt.wikipedia.org/?curid=${p.pageid}`,
            });
        }
        return itens.sort((a, b) => (b.foto ? 1 : 0) - (a.foto ? 1 : 0));
    } catch (e) { console.warn('Wikipédia indisponível', e); return []; }
}

function distKm([la1, lo1], [la2, lo2]) {
    const r = Math.PI / 180, dla = (la2 - la1) * r, dlo = (lo2 - lo1) * r;
    const a = Math.sin(dla / 2) ** 2 + Math.cos(la1 * r) * Math.cos(la2 * r) * Math.sin(dlo / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(a));
}
async function buscarWikipediaTexto(centro, cidade, estadoNome) {
    // Reforço: artigos que citam a cidade (ex.: "Igreja Matriz de X"), só os que ficam a até 40 km dela
    const url = 'https://pt.wikipedia.org/w/api.php?action=query&format=json&origin=*&generator=search'
        + `&gsrsearch=${encodeURIComponent(`${cidade} ${estadoNome}`)}&gsrnamespace=0&gsrlimit=30`
        + '&prop=pageimages%7Cextracts%7Cdescription%7Ccoordinates&piprop=thumbnail&pithumbsize=700'
        + '&exintro=1&explaintext=1&exsentences=2&exlimit=max&colimit=max';
    try {
        const resp = await fetch(url);
        if (!resp.ok) return [];
        const data = await resp.json();
        const paginas = Object.values(data.query?.pages || {}).sort((a, b) => (a.index || 0) - (b.index || 0));
        const itens = [];
        for (const p of paginas) {
            const c = p.coordinates?.[0];
            if (!p.title || !c || norm(p.title) === norm(cidade) || WIKI_IGNORAR.test(p.description || '')) continue;
            if (distKm(centro, [c.lat, c.lon]) > 40) continue;
            itens.push({ nome: p.title, categoria: p.description || 'ponto de interesse',
                         descricao: (p.extract || p.description || '').slice(0, 240), lat: c.lat, lon: c.lon,
                         foto: p.thumbnail?.source || null, link: `https://pt.wikipedia.org/?curid=${p.pageid}` });
        }
        return itens.sort((a, b) => (b.foto ? 1 : 0) - (a.foto ? 1 : 0));
    } catch (e) { console.warn('Busca na Wikipédia indisponível', e); return []; }
}
function prepararAtracoes(elementos, base, notas, fixos) {
    const nomesFixos = fixos.map((n) => norm(n));
    const vistos = new Set();
    const itens = [];
    for (const e of elementos) {
        const tags = e.tags || {};
        const nome = tags.name || tags['name:pt'];
        const lat = e.lat ?? e.center?.lat, lon = e.lon ?? e.center?.lon;
        if (!nome || lat == null || lon == null || TURISMO_IGNORADO.has(tags.tourism)) continue;
        const n = norm(nome);
        if (!n || vistos.has(n)) continue;
        if (nomesFixos.some((f) => f === n || (f.length >= 6 && n.length >= 6 && (f.includes(n) || n.includes(f))))) continue;
        vistos.add(n);
        const categoria = categoriaAtracao(tags);
        itens.push({ ...base, nome, categoria, descricao: `Categoria: ${categoria}.`, lat: Number(lat), lon: Number(lon),
                     link: linkDe(tags), wikimedia: tags.wikimedia_commons, ponto: notas[n], pontuacao: pontuacao(tags) });
    }
    return itens.sort((a, b) => b.pontuacao - a.pontuacao);
}

/* ---------- tela da cidade ---------- */
function novoGrupo(titulo) {
    const raiz = criar('div', { class: 'grupo', hidden: true }, [criar('h3', { class: 'subtitulo-grade', text: titulo })]);
    return { raiz, add(card) { raiz.hidden = false; raiz.append(card); }, vazio: () => !raiz.querySelector('.destino'),
             titulo(texto) { raiz.querySelector('.subtitulo-grade').textContent = texto; } };
}
function cardComunidade(base, p) {
    const pendente = p.status === 'pendente';
    return criarCard({ ...base, nome: p.nome, descricao: p.descricao, ponto: p, pendente, categoria: 'sugestão da comunidade',
                       selo: pendente ? 'Aguardando aprovação' : 'Enviado pela comunidade', seloTipo: pendente ? 'pendente' : 'comunidade' });
}

async function mostrarCidade({ cidade, estadoNome, uf, centro, comOSM }) {
    const token = ++renderId;
    limparMarcadoresAtracoes();
    listaDestinos.replaceChildren();
    const g = { famosos: novoGrupo('Pontos turísticos famosos'), comunidade: novoGrupo('Enviados pela comunidade'), outras: novoGrupo(`Outras atrações perto de ${cidade}`) };
    const carregando = criar('p', { class: 'carregando', text: 'Carregando pontos turísticos…' });
    listaDestinos.append(carregando, g.famosos.raiz, g.comunidade.raiz, g.outras.raiz);
    const base = { cidade, estadoNome, uf, centro, token };
    vista = { cidade, uf, base, g };

    // a busca no OpenStreetMap roda em paralelo com a consulta ao nosso servidor
    const promessaOSM = comOSM ? buscarAtracoes(centro).then((itens) => ({ ok: true, itens }), () => ({ ok: false, itens: [] }))
                               : Promise.resolve({ ok: true, itens: [] });
    const promessaGoogle = fetch(`/api/google-pontos?cidade=${encodeURIComponent(cidade)}&estado=${encodeURIComponent(uf)}`)
        .then((r) => (r.ok ? r.json() : { itens: [] })).then((j) => j.itens || []).catch(() => []);
    const promessaWiki = centro ? buscarWikipedia(centro, cidade) : Promise.resolve([]);
    let dados = { famosos: [], comunidade: [], notas: {} };
    try {
        const r = await fetch(`/api/cidade?cidade=${encodeURIComponent(cidade)}&estado=${encodeURIComponent(uf)}`);
        if (r.ok) dados = await r.json();
    } catch (e) { console.warn('Servidor indisponível', e); }
    if (token !== renderId) return;

    // 1) os dois pontos famosos da cidade (curadoria) e as sugestões da comunidade
    const curados = dados.famosos.map((f) => ({ ...base, nome: f.nome, descricao: f.descricao, busca: f.busca, foto: f.foto, ponto: f.ponto,
                                                categoria: 'ponto turístico', selo: 'Ponto famoso', seloTipo: 'famoso', geo: true }));
    curados.forEach((d) => g.famosos.add(criarCard(d)));
    dados.comunidade.forEach((p) => g.comunidade.add(cardComunidade(base, p)));
    if (!comOSM) carregando.remove(); else carregando.textContent = 'Buscando mais atrações no mapa…';
    if (comOSM) curados.forEach((d) => localizarNoMapa(d));   // coloca os famosos no mapa (fila de 1 por segundo)

    // 2) atrações do OpenStreetMap
    const osm = await promessaOSM;
    if (token !== renderId) return;
    carregando.remove();
    const google = (await promessaGoogle).map((g2) => ({
        ...base, nome: g2.nome, categoria: g2.categoria, lat: g2.lat, lon: g2.lon, foto: g2.foto, link: g2.link,
        descricao: `${g2.categoria}${g2.nota ? ` · Google: ★ ${formatarNota(g2.nota)} (${g2.total || 0})` : ''}${g2.foto_autor ? ` · Foto: ${g2.foto_autor}` : ''}`,
        ponto: dados.notas[norm(g2.nome)], pontuacao: 100 + (g2.total || 0) }));
    if (token !== renderId) return;
    const fixos = [...curados.map((c) => c.nome), ...dados.comunidade.map((c) => c.nome)];
    const googleNovos = google.filter((g2) => !fixos.some((f) => norm(f) === norm(g2.nome)));
    const nomesJa = [...fixos, ...googleNovos.map((c) => c.nome)];
    const wikiNovos = (await promessaWiki)
        .filter((w) => !nomesJa.some((f) => norm(f) === norm(w.nome)))
        .map((w) => ({ ...base, ...w, ponto: dados.notas[norm(w.nome)], selo: undefined }));
    if (token !== renderId) return;
    const atracoes = [...googleNovos, ...wikiNovos,
                      ...prepararAtracoes(osm.itens, base, dados.notas, [...nomesJa, ...wikiNovos.map((c) => c.nome)])];
    let restantes = atracoes;
    if (!curados.length && atracoes.length) {       // cidade sem curadoria: os 2 lugares mais notáveis viram os "famosos"
        g.famosos.titulo(`Destaques de ${cidade}`);
        atracoes.slice(0, 2).forEach((d) => {
            d.selo = 'Destaque da cidade'; d.seloTipo = 'famoso';
            g.famosos.add(criarCard(d)); adicionarMarcador(d);
        });
        restantes = atracoes.slice(2);
    }
    restantes.slice(0, 30).forEach((d) => { g.outras.add(criarCard(d)); adicionarMarcador(d); });

    // 3) reforço: se a cidade tem menos de 5 lugares, amplia a busca (30 km, igrejas, praças, lagos, Wikipédia por texto)
    const MINIMO = 5;
    const contar = () => listaDestinos.querySelectorAll('.destino h3').length;
    if (comOSM && centro && contar() < MINIMO) {
        const aviso2 = criar('p', { class: 'carregando', text: 'Poucos lugares encontrados. Ampliando a busca…' });
        listaDestinos.append(aviso2);
        const [wikiTxt, osmAmplo] = await Promise.all([
            buscarWikipediaTexto(centro, cidade, estadoNome),
            buscarAtracoes(centro, true).catch(() => [])]);
        aviso2.remove();
        if (token !== renderId) return;
        const jaMostrados = [...listaDestinos.querySelectorAll('.destino h3')].map((h) => h.textContent);
        const wikiExtra = wikiTxt.filter((w) => !jaMostrados.some((n) => norm(n) === norm(w.nome)))
            .map((w) => ({ ...base, ...w, ponto: dados.notas[norm(w.nome)] }));
        const osmExtra = prepararAtracoes(osmAmplo, base, dados.notas, [...jaMostrados, ...wikiExtra.map((w) => w.nome)]);
        [...wikiExtra, ...osmExtra].slice(0, 20).forEach((d) => { g.outras.add(criarCard(d)); adicionarMarcador(d); });
    }

    if (g.famosos.vazio() && g.comunidade.vazio() && g.outras.vazio()) {
        listaDestinos.append(criar('article', { class: 'destino' }, [criar('div', { class: 'destino-conteudo' }, [
            criar('h3', { text: 'Nenhum ponto turístico encontrado' }),
            criar('p', { text: osm.ok ? 'Ainda não há atrações cadastradas para esta cidade. Que tal enviar uma sugestão no formulário abaixo?'
                                      : 'Não foi possível consultar o mapa agora. Verifique a conexão e tente novamente.' })])]));
    } else if (!osm.ok) {
        listaDestinos.append(criar('p', { class: 'carregando', text: 'Não foi possível carregar as demais atrações do mapa agora.' }));
    }
}

/* ---------- busca por cidade ---------- */
function preencherEnvio(cidade, uf) {
    const c = document.querySelector('#envio-cidade'), e = document.querySelector('#envio-estado');
    if (c && !c.dataset.sujo) c.value = cidade;
    if (e && !e.dataset.sujo) e.value = uf;
}


/* ---------- coordenadas da cidade (3 fontes, para não depender de uma só) ---------- */
async function pegarJson(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
}
async function descobrirCentro(cidade, estadoNome) {
    const tentativas = [
        async () => {   // 1) Nominatim (OpenStreetMap)
            const res = await pegarJson(`https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${encodeURIComponent(`${cidade}, ${estadoNome}, Brasil`)}`);
            return res.length ? [Number(res[0].lat), Number(res[0].lon)] : null;
        },
        async () => {   // 2) Open-Meteo (geocodificação gratuita, sem chave)
            const res = await pegarJson(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(cidade)}&count=30&language=pt&format=json&countryCode=BR`);
            const achada = (res.results || []).find((r) => norm(r.admin1) === norm(estadoNome));
            return achada ? [achada.latitude, achada.longitude] : null;
        },
        async () => {   // 3) Wikipédia (página do município)
            const res = await pegarJson(`https://pt.wikipedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrsearch=${encodeURIComponent(`${cidade} ${estadoNome} município`)}&gsrlimit=5&prop=coordinates&colimit=max`);
            const pag = Object.values(res.query?.pages || {}).sort((a, b) => (a.index || 0) - (b.index || 0)).find((p) => p.coordinates?.length);
            return pag ? [pag.coordinates[0].lat, pag.coordinates[0].lon] : null;
        },
    ];
    for (const t of tentativas) {
        try { const c = await t(); if (c) return c; } catch (e) { console.warn('Fonte de coordenadas falhou', e); }
    }
    throw new Error('Não foi possível localizar a cidade em nenhuma fonte');
}

botaoBuscar.addEventListener('click', async () => {
    if (!seletorEstado.value || !seletorCidade.value) {
        aviso.textContent = 'Escolha um estado e uma cidade para continuar.'; return;
    }
    const uf = seletorEstado.value;
    const estadoNome = seletorEstado.selectedOptions[0].text;
    const cidadeNome = seletorCidade.selectedOptions[0].text;
    const minha = ++buscaId;   // só a busca mais recente pode mexer na tela
    const atual = () => minha === buscaId;
    aviso.textContent = `Localizando ${cidadeNome} - ${estadoNome} e buscando atrações...`;
    tituloDestinos.textContent = `Conheça ${cidadeNome}`;
    subtituloDestinos.textContent = `Pontos famosos e locais de interesse em ${cidadeNome}, ${estadoNome}.`;
    listaDestinos.replaceChildren(criar('p', { class: 'carregando', text: 'Carregando pontos turísticos…' }));
    document.querySelector('#lugares').scrollIntoView({ behavior: 'smooth', block: 'start' });
    try {
        const centroEncontrado = await descobrirCentro(cidadeNome, estadoNome);
        if (!atual()) return;
        const centro = centroEncontrado;
        mapa.setView(centro, 12);
        if (marcadorCidade) mapa.removeLayer(marcadorCidade);
        marcadorCidade = L.marker(centro, { icon: icone }).addTo(mapa).bindPopup(`<strong>${textoSeguro(cidadeNome)} - ${textoSeguro(estadoNome)}</strong>`).openPopup();
        preencherEnvio(cidadeNome, uf);
        aviso.textContent = 'Buscando pontos famosos e atrações perto da cidade...';
        await mostrarCidade({ cidade: cidadeNome, estadoNome, uf, centro, comOSM: true });
        if (atual()) aviso.textContent = `Mapa e atrações atualizados para ${cidadeNome} - ${estadoNome}.`;
    } catch (erro) {
        console.error(erro);
        if (!atual()) return;   // uma busca mais nova já está na tela
        aviso.textContent = 'Não foi possível carregar a cidade ou as atrações. Tente novamente mais tarde.';
        listaDestinos.replaceChildren(criar('article', { class: 'destino' }, [criar('div', { class: 'destino-conteudo' }, [
            criar('h3', { text: 'Não foi possível carregar as atrações' }),
            criar('p', { text: `Verifique a conexão com a internet e tente novamente. (Detalhe: ${erro && erro.message ? erro.message : erro})` })])]));
    }
});

/* ---------- enviar ponto turístico ---------- */
const formEnvio = document.querySelector('#form-envio');
if (formEnvio) {
    const retornoEnvio = document.querySelector('#retorno-envio');
    ['#envio-cidade', '#envio-estado'].forEach((s) => document.querySelector(s).addEventListener('input', (e) => { e.target.dataset.sujo = '1'; }));

    function itemDeEnvio(p) {
        const rotulo = { pendente: 'Aguardando aprovação', aprovado: 'Publicado', rejeitado: 'Não aprovado' }[p.status] || p.status;
        return criar('li', {}, [criar('strong', { text: p.nome }), ` — ${p.cidade}, ${p.estado} `, criar('span', { class: `selo ${p.status}`, text: rotulo })]);
    }

    formEnvio.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const botao = formEnvio.querySelector('button[type=submit]');
        const dados = Object.fromEntries(new FormData(formEnvio).entries());
        botao.disabled = true; retornoEnvio.className = 'retorno'; retornoEnvio.textContent = 'Enviando…';
        try {
            const resp = await fetch('/api/enviar-ponto', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dados) });
            const j = await resp.json().catch(() => ({}));
            if (!resp.ok || !j.ok) throw new Error(j.erro || `Não foi possível enviar (erro ${resp.status}). Feche o terminal, rode "python app.py" de novo e atualize a página com Ctrl+F5.`);
            retornoEnvio.className = 'retorno sucesso'; retornoEnvio.textContent = j.mensagem;
            mostrarAviso(j.mensagem, 'sucesso');
            document.querySelector('#meus-envios').prepend(itemDeEnvio(j.ponto));
            document.querySelector('#sem-envios').hidden = true;
            // se a cidade do envio é a que está na tela, o novo ponto já aparece (marcado como pendente)
            if (vista && norm(vista.cidade) === norm(j.ponto.cidade) && vista.uf === j.ponto.uf) vista.g.comunidade.add(cardComunidade(vista.base, j.ponto));
            formEnvio.querySelector('#envio-nome').value = '';
            formEnvio.querySelector('#envio-descricao').value = '';
        } catch (e) {
            retornoEnvio.className = 'retorno erro'; retornoEnvio.textContent = e.message;
        } finally { botao.disabled = false; }
    });
}

/* ---------- início ---------- */
carregarEstados();
tituloDestinos.textContent = 'Conheça Bauru';
subtituloDestinos.textContent = 'Pontos em destaque. Escolha outra cidade no filtro para ver os pontos famosos de lá.';
mostrarCidade({ cidade: 'Bauru', estadoNome: 'São Paulo', uf: 'SP', centro: CENTRO_BAURU, comOSM: false });
