# Pontos turísticos famosos por cidade (curadoria).
# Para cidades que NÃO estão aqui, o site sugere automaticamente os 2 pontos mais
# conhecidos segundo o OpenStreetMap (os que têm página na Wikipédia/Wikidata).
#
# Para adicionar uma cidade, copie uma linha abaixo:
#   ('Nome da cidade (como no IBGE)', 'UF', [P('Local 1', 'descrição'), P('Local 2', 'descrição')])
# P(nome, descricao, busca=None, foto=None)
#   busca -> texto alternativo usado para achar o local no mapa
#   foto  -> caminho de uma foto local (ex.: '/static/img/jardim.jpg'); sem isso, busca no Wikimedia Commons


def P(nome, descricao, busca=None, foto=None):
    return {'nome': nome, 'descricao': descricao, 'busca': busca, 'foto': foto}


FAMOSOS_LISTA = [
    # ---------- Cidade de origem do projeto ----------
    ('Bauru', 'SP', [
        P('Jardim Botânico', 'Uma opção para apreciar a natureza e passear ao ar livre.',
          busca='Jardim Botânico Municipal de Bauru', foto='/static/img/jardim.jpg'),
        P('Parque Vitória Régia', 'Espaço público conhecido por receber visitantes e eventos.',
          foto='/static/img/parque.jpg'),
    ]),

    # ---------- Capitais ----------
    ('Rio Branco', 'AC', [
        P('Palácio Rio Branco', 'Prédio histórico no centro da cidade, ligado à história política e cultural do Acre.'),
        P('Parque Ambiental Chico Mendes', 'Área verde com trilhas, em homenagem ao seringueiro e ativista Chico Mendes.'),
    ]),
    ('Maceió', 'AL', [
        P('Piscinas Naturais de Pajuçara', 'Piscinas formadas por recifes, visitadas de jangada na maré baixa.', busca='Praia de Pajuçara'),
        P('Praia de Ponta Verde', 'Praia urbana com calçadão movimentado, quiosques e boa estrutura.'),
    ]),
    ('Macapá', 'AP', [
        P('Fortaleza de São José de Macapá', 'Fortificação colonial do século XVIII às margens do Rio Amazonas.'),
        P('Marco Zero do Equador', 'Monumento que marca a passagem da linha do Equador pela cidade.'),
    ]),
    ('Manaus', 'AM', [
        P('Teatro Amazonas', 'Casa de ópera da época da borracha, símbolo da cidade, com cúpula colorida.'),
        P('Encontro das Águas', 'Os rios Negro e Solimões correm lado a lado, sem se misturar de imediato.'),
    ]),
    ('Salvador', 'BA', [
        P('Pelourinho', 'Centro histórico de casarões coloridos, igrejas barrocas e muita música.'),
        P('Elevador Lacerda', 'Liga a Cidade Alta à Cidade Baixa, com vista para a Baía de Todos os Santos.'),
    ]),
    ('Fortaleza', 'CE', [
        P('Praia de Iracema', 'Orla com bares, restaurantes e vida noturna, ótima para o pôr do sol.'),
        P('Mercado Central de Fortaleza', 'Mercado de artesanato e lembranças no centro da cidade.'),
    ]),
    ('Brasília', 'DF', [
        P('Catedral Metropolitana de Brasília', 'Projeto de Oscar Niemeyer, com colunas curvas e vitrais coloridos.'),
        P('Congresso Nacional', 'Sede do Legislativo federal, com as torres gêmeas e as cúpulas de Niemeyer.'),
    ]),
    ('Vitória', 'ES', [
        P('Palácio Anchieta', 'Sede do governo estadual, no centro histórico, erguido onde ficava o colégio jesuíta.'),
        P('Parque Moscoso', 'Parque tradicional do centro, com lago e áreas de sombra.'),
    ]),
    ('Goiânia', 'GO', [
        P('Praça Cívica', 'Coração do projeto art déco da cidade, cercada por prédios públicos históricos.'),
        P('Bosque dos Buritis', 'Parque urbano com lago, trilhas e áreas verdes, bom para caminhadas.'),
    ]),
    ('São Luís', 'MA', [
        P('Centro Histórico de São Luís', 'Conjunto de casarões com azulejos portugueses, Patrimônio Mundial da UNESCO.',
          busca='Centro Histórico, Praia Grande'),
        P('Palácio dos Leões', 'Palácio histórico no centro, sede do governo estadual.'),
    ]),
    ('Cuiabá', 'MT', [
        P('Catedral Basílica do Senhor Bom Jesus de Cuiabá', 'Catedral na Praça da República, no coração do centro histórico.'),
        P('Parque Mãe Bonifácia', 'Grande parque urbano com trilhas e áreas verdes.'),
    ]),
    ('Campo Grande', 'MS', [
        P('Parque das Nações Indígenas', 'Um dos maiores parques urbanos do país, com pista de caminhada e lago.'),
        P('Bioparque Pantanal', 'Complexo com aquário de água doce dedicado às espécies do Pantanal.'),
    ]),
    ('Belo Horizonte', 'MG', [
        P('Praça da Liberdade', 'Praça central cercada por palácios e museus do Circuito Liberdade.'),
        P('Igrejinha da Pampulha', 'Capela projetada por Niemeyer, com painéis de azulejos de Portinari.',
          busca='Igreja de São Francisco de Assis, Pampulha'),
    ]),
    ('Belém', 'PA', [
        P('Ver-o-Peso', 'Mercado e feira à beira da baía, famoso pelos produtos e ervas da Amazônia.'),
        P('Estação das Docas', 'Antigos galpões do porto transformados em área de bares, restaurantes e passeios.'),
    ]),
    ('João Pessoa', 'PB', [
        P('Praia de Tambaú', 'Praia urbana com orla movimentada, quiosques e feirinha de artesanato.'),
        P('Farol do Cabo Branco', 'Farol próximo à Ponta do Seixas, o ponto mais oriental das Américas.'),
    ]),
    ('Curitiba', 'PR', [
        P('Jardim Botânico de Curitiba', 'Famosa estufa de ferro e vidro cercada por jardins franceses.'),
        P('Ópera de Arame', 'Teatro de estrutura tubular de aço e teto transparente em meio à mata.'),
    ]),
    ('Recife', 'PE', [
        P('Marco Zero', 'Praça do Recife Antigo com a rosa dos ventos e vista para os arrecifes.', busca='Marco Zero, Recife Antigo'),
        P('Instituto Ricardo Brennand', 'Complexo com castelo, museu e jardins, com acervo de arte e armas históricas.'),
    ]),
    ('Teresina', 'PI', [
        P('Parque Encontro dos Rios', 'Local onde os rios Poti e Parnaíba se encontram, com área de lazer e artesanato.'),
        P('Ponte Estaiada', 'Cartão-postal da cidade sobre o Rio Poti, famosa pela iluminação noturna.'),
    ]),
    ('Rio de Janeiro', 'RJ', [
        P('Cristo Redentor', 'Estátua no alto do Corcovado e uma das Sete Maravilhas do Mundo Moderno.'),
        P('Pão de Açúcar', 'Morro com bondinho e vista panorâmica da Baía de Guanabara.'),
    ]),
    ('Natal', 'RN', [
        P('Forte dos Reis Magos', 'Fortaleza do século XVI na foz do Rio Potengi, marco da fundação da cidade.'),
        P('Morro do Careca', 'Duna junto à Praia de Ponta Negra, símbolo turístico de Natal.'),
    ]),
    ('Porto Alegre', 'RS', [
        P('Usina do Gasômetro', 'Antiga usina de energia à beira do Guaíba, hoje centro cultural com vista para o pôr do sol.'),
        P('Mercado Público Central', 'Mercado histórico do centro, com bancas de queijos, temperos e restaurantes.'),
    ]),
    ('Porto Velho', 'RO', [
        P('Estrada de Ferro Madeira-Mamoré', 'Ferrovia histórica do ciclo da borracha, com pátio e locomotivas preservadas.'),
        P('Praça das Três Caixas d\'Água', 'Antigas caixas d\'água de ferro, marco histórico da cidade.', busca='Caixas d\'Água'),
    ]),
    ('Boa Vista', 'RR', [
        P('Orla Taumanan', 'Orla às margens do Rio Branco, com bares, quiosques e área de passeio.'),
        P('Praça do Centro Cívico', 'Praça no centro do traçado em forma de leque da cidade.'),
    ]),
    ('Florianópolis', 'SC', [
        P('Ponte Hercílio Luz', 'Ponte pênsil histórica, cartão-postal da cidade, ligando a ilha ao continente.'),
        P('Praia da Joaquina', 'Praia de dunas e ondas fortes, conhecida pelo surfe e pelo sandboard.'),
    ]),
    ('São Paulo', 'SP', [
        P('Avenida Paulista', 'Principal avenida da cidade, com museus, centros culturais e muita vida urbana.'),
        P('Parque Ibirapuera', 'Maior parque urbano da cidade, com museus, lago e obras de Niemeyer.'),
    ]),
    ('Aracaju', 'SE', [
        P('Orla de Atalaia', 'Longa orla com calçadão, quiosques e atrações de lazer.'),
        P('Passarela do Caranguejo', 'Polo gastronômico à beira-mar, com restaurantes e bares.'),
    ]),
    ('Palmas', 'TO', [
        P('Praça dos Girassóis', 'Grande praça central, cercada pelos principais prédios do governo do Tocantins.'),
        P('Praia da Graciosa', 'Praia artificial às margens do Lago de Palmas, com bares e restaurantes.'),
    ]),

    # ---------- Outros destinos muito procurados ----------
    ('Foz do Iguaçu', 'PR', [
        P('Cataratas do Iguaçu', 'Conjunto de quedas d\'água na fronteira com a Argentina, Patrimônio Mundial.'),
        P('Itaipu Binacional', 'Uma das maiores usinas hidrelétricas do mundo, com visitas guiadas.'),
    ]),
    ('Gramado', 'RS', [
        P('Lago Negro', 'Lago rodeado de floresta, com pedalinhos e clima de serra.'),
        P('Rua Coberta', 'Calçadão no centro, com lojas, cafés e eventos.'),
    ]),
    ('Canela', 'RS', [
        P('Catedral de Pedra', 'Catedral neogótica no centro de Canela.'),
        P('Parque Estadual do Caracol', 'Parque com trilhas e a famosa Cascata do Caracol.'),
    ]),
    ('Paraty', 'RJ', [
        P('Centro Histórico de Paraty', 'Ruas de pedra e casarões coloridos da época colonial.'),
        P('Igreja de Nossa Senhora dos Remédios', 'Igreja matriz do centro histórico.'),
    ]),
    ('Petrópolis', 'RJ', [
        P('Museu Imperial', 'Antigo palácio de verão de Dom Pedro II, com acervo da família imperial.'),
        P('Catedral de São Pedro de Alcântara', 'Catedral neogótica que abriga o mausoléu imperial.'),
    ]),
    ('Armação dos Búzios', 'RJ', [
        P('Rua das Pedras', 'Rua charmosa com restaurantes, lojas e vida noturna.'),
        P('Praia da Ferradura', 'Praia de águas calmas em formato de ferradura.'),
    ]),
    ('Angra dos Reis', 'RJ', [
        P('Ilha Grande', 'Ilha com trilhas, praias e vilarejos sem carros.'),
        P('Praia de Lopes Mendes', 'Praia extensa de areia clara, muito procurada na Ilha Grande.'),
    ]),
    ('Niterói', 'RJ', [
        P('Museu de Arte Contemporânea de Niterói', 'Museu de Niemeyer em formato de disco, com vista para a Baía de Guanabara.', busca='MAC Niterói'),
        P('Fortaleza de Santa Cruz da Barra', 'Fortaleza histórica na entrada da Baía de Guanabara.'),
    ]),
    ('Itatiaia', 'RJ', [
        P('Parque Nacional do Itatiaia', 'Primeiro parque nacional do Brasil, com cachoeiras e trilhas.'),
        P('Pico das Agulhas Negras', 'Um dos pontos mais altos do país, destino de trilheiros.'),
    ]),
    ('Teresópolis', 'RJ', [
        P('Parque Nacional da Serra dos Órgãos', 'Parque de montanha com trilhas, piscinas naturais e mirantes.'),
        P('Dedo de Deus', 'Formação rochosa em forma de dedo, símbolo da região.'),
    ]),
    ('Ouro Preto', 'MG', [
        P('Igreja de São Francisco de Assis', 'Obra-prima do barroco mineiro, com projeto de Aleijadinho.'),
        P('Museu da Inconfidência', 'Museu na Praça Tiradentes sobre a Inconfidência Mineira e a arte colonial.'),
    ]),
    ('Tiradentes', 'MG', [
        P('Igreja Matriz de Santo Antônio', 'Matriz barroca com muito douramento, no alto do centro histórico.'),
        P('Chafariz de São José de Botas', 'Chafariz histórico no centro da cidade.'),
    ]),
    ('Diamantina', 'MG', [
        P('Casa da Chica da Silva', 'Casarão do século XVIII ligado à história de Chica da Silva.'),
        P('Mercado Velho', 'Antigo mercado de tropeiros no centro histórico.'),
    ]),
    ('Juiz de Fora', 'MG', [
        P('Museu Mariano Procópio', 'Museu em uma antiga villa com jardins projetados por Glaziou.'),
        P('Parque Halfeld', 'Praça arborizada no centro da cidade.'),
    ]),
    ('Campos do Jordão', 'SP', [
        P('Horto Florestal', 'Área de mata de araucárias com trilhas e cachoeiras.'),
        P('Palácio Boa Vista', 'Residência de inverno do governo paulista, com museu e jardins.'),
    ]),
    ('Aparecida', 'SP', [
        P('Basílica de Nossa Senhora Aparecida', 'Santuário nacional, um dos maiores templos católicos do mundo.', busca='Basílica Nacional de Aparecida'),
        P('Passarela da Fé', 'Passarela que liga a Basílica Velha ao santuário nacional.'),
    ]),
    ('Santos', 'SP', [
        P('Aquário Municipal de Santos', 'Aquário com espécies marinhas, perto da praia.'),
        P('Museu do Café', 'Museu no antigo prédio da Bolsa Oficial do Café.'),
    ]),
    ('Campinas', 'SP', [
        P('Bosque dos Jequitibás', 'Parque com mata, zoológico e áreas de lazer.'),
        P('Catedral Metropolitana de Campinas', 'Catedral de arquitetura imponente no centro da cidade.'),
    ]),
    ('Ribeirão Preto', 'SP', [
        P('Theatro Pedro II', 'Teatro histórico do centro, ícone da época do café.'),
        P('Bosque Municipal Fábio Barreto', 'Bosque urbano para caminhadas e passeios em família.'),
    ]),
    ('Piracicaba', 'SP', [
        P('Rua do Porto', 'Área às margens do Rio Piracicaba, com bares, restaurantes e a roda d\'água.'),
        P('Engenho Central', 'Antigo engenho de açúcar transformado em espaço cultural e de lazer.'),
    ]),
    ('Ilhabela', 'SP', [
        P('Praia de Castelhanos', 'Praia selvagem de mar aberto, acessada por estrada de terra ou barco.'),
        P('Cachoeira da Toca', 'Cachoeira com poços para banho em meio à Mata Atlântica.'),
    ]),
    ('Bonito', 'MS', [
        P('Gruta do Lago Azul', 'Caverna com lago de águas azuis cristalinas.'),
        P('Rio Sucuri', 'Rio de águas transparentes, famoso pela flutuação com peixes.'),
    ]),
    ('Olinda', 'PE', [
        P('Sé de Olinda', 'Catedral no alto da cidade, com vista para o Recife e o mar.', busca='Catedral da Sé, Olinda'),
        P('Mosteiro de São Bento', 'Mosteiro histórico com igreja barroca.'),
    ]),
    ('Ipojuca', 'PE', [
        P('Praia de Porto de Galinhas', 'Praia famosa pelas piscinas naturais formadas por recifes.'),
        P('Praia de Muro Alto', 'Praia de águas calmas protegida por recifes.'),
    ]),
    ('Fernando de Noronha', 'PE', [
        P('Baía do Sancho', 'Frequentemente apontada entre as praias mais bonitas do mundo.'),
        P('Morro do Pico', 'Formação rochosa que é o ponto mais alto do arquipélago e seu grande símbolo.'),
    ]),
    ('Porto Seguro', 'BA', [
        P('Centro Histórico de Porto Seguro', 'Cidade Histórica no alto, com igrejas e casario do período colonial.'),
        P('Praia de Taperapuã', 'Praia com barracas e vida agitada durante o dia.'),
    ]),
    ('Ilhéus', 'BA', [
        P('Catedral de São Sebastião', 'Catedral no centro, cenário de histórias de Jorge Amado.'),
        P('Casa de Cultura Jorge Amado', 'Casa onde o escritor viveu na infância, hoje espaço cultural.'),
    ]),
    ('Jijoca de Jericoacoara', 'CE', [
        P('Pedra Furada', 'Formação rochosa com um arco natural, símbolo de Jericoacoara.'),
        P('Duna do Pôr do Sol', 'Duna onde o fim de tarde reúne moradores e turistas.'),
    ]),
    ('Barreirinhas', 'MA', [
        P('Parque Nacional dos Lençóis Maranhenses', 'Dunas brancas com lagoas de água da chuva.'),
        P('Lagoa Azul', 'Uma das lagoas mais visitadas dos Lençóis Maranhenses.'),
    ]),
    ('Parnaíba', 'PI', [
        P('Porto das Barcas', 'Conjunto de armazéns históricos às margens do Rio Igaraçu.'),
        P('Delta do Parnaíba', 'Delta com ilhas, dunas e mangues, explorado em passeios de barco.'),
    ]),
    ('Maragogi', 'AL', [
        P('Galés de Maragogi', 'Piscinas naturais em alto-mar, acessadas de barco.'),
        P('Praia de Antunes', 'Praia de águas calmas e coqueirais.'),
    ]),
    ('Chapada dos Guimarães', 'MT', [
        P('Cachoeira Véu de Noiva', 'Cachoeira de grande queda no Parque Nacional da Chapada dos Guimarães.'),
        P('Portão do Inferno', 'Mirante com vista para um grande vale de paredões de arenito.'),
    ]),
    ('Pirenópolis', 'GO', [
        P('Igreja Matriz Nossa Senhora do Rosário', 'Igreja histórica do centro, símbolo da cidade.'),
        P('Cachoeira do Abade', 'Cachoeira com poços para banho e trilha na mata.'),
    ]),
    ('Balneário Camboriú', 'SC', [
        P('Parque Unipraia', 'Parque com bondinhos que sobem até mirantes sobre a cidade e o mar.'),
        P('Cristo Luz', 'Monumento iluminado, ponto de vista conhecido da cidade.'),
    ]),
    ('Joinville', 'SC', [
        P('Museu Nacional da Imigração e Colonização', 'Palácio histórico que conta a história da imigração na região.'),
        P('Rua das Palmeiras', 'Rua arborizada com casarões históricos.'),
    ]),
    ('Pelotas', 'RS', [
        P('Mercado Público de Pelotas', 'Mercado histórico no centro, com comércio e restaurantes.'),
        P('Charqueada São João', 'Antiga charqueada com visitas guiadas sobre a história da cidade.'),
    ]),
    ('Londrina', 'PR', [
        P('Lago Igapó', 'Lagos com calçadões usados para caminhada, esporte e lazer.'),
        P('Catedral Metropolitana de Londrina', 'Catedral moderna e imponente no centro da cidade.'),
    ]),
    ('Maringá', 'PR', [
        P('Parque do Ingá', 'Parque urbano com mata nativa, lago e trilhas.'),
        P('Catedral Basílica Menor Nossa Senhora da Glória', 'Catedral de torre cônica, símbolo da cidade.'),
    ]),
    ('Ponta Grossa', 'PR', [
        P('Parque Estadual de Vila Velha', 'Formações rochosas de arenito e lagoas, com trilhas.'),
        P('Buraco do Padre', 'Furna com cachoeira e rio subterrâneo.'),
    ]),
]
