
USE guia_turistico;

CREATE TABLE usuarios (
    id INT NOT NULL AUTO_INCREMENT,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    perfil VARCHAR(20) NOT NULL DEFAULT 'visitante',
    data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE (email)
) ENGINE=InnoDB;

CREATE TABLE categorias (
    id INT NOT NULL AUTO_INCREMENT,
    nome VARCHAR(50) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (nome)
) ENGINE=InnoDB;

CREATE TABLE pontos_turisticos (
    id INT NOT NULL AUTO_INCREMENT,
    usuario_id INT NOT NULL,
    nome VARCHAR(150) NOT NULL,
    descricao TEXT NOT NULL,
    foto VARCHAR(255),
    uf CHAR(2) NOT NULL,
    cidade VARCHAR(100) NOT NULL,
    codigo_ibge INT NOT NULL,
    latitude DECIMAL(10,7) NOT NULL,
    longitude DECIMAL(10,7) NOT NULL,
    aprovado TINYINT(1) NOT NULL DEFAULT 0,
    data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
) ENGINE=InnoDB;

CREATE TABLE ponto_categoria (
    ponto_id INT NOT NULL,
    categoria_id INT NOT NULL,
    PRIMARY KEY (ponto_id, categoria_id),
    FOREIGN KEY (ponto_id)
        REFERENCES pontos_turisticos(id),
    FOREIGN KEY (categoria_id)
        REFERENCES categorias(id)
) ENGINE=InnoDB;

CREATE TABLE avaliacoes (
    id INT NOT NULL AUTO_INCREMENT,
    usuario_id INT NOT NULL,
    ponto_id INT NOT NULL,
    estrelas INT NOT NULL,
    comentario TEXT,
    data_avaliacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE (usuario_id, ponto_id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (ponto_id) REFERENCES pontos_turisticos(id)
) ENGINE=InnoDB;

CREATE TABLE favoritos (
    usuario_id INT NOT NULL,
    ponto_id INT NOT NULL,
    data_adicionado TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (usuario_id, ponto_id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (ponto_id) REFERENCES pontos_turisticos(id)
) ENGINE=InnoDB;

CREATE TABLE roteiros (
    id INT NOT NULL AUTO_INCREMENT,
    usuario_id INT NOT NULL,
    nome VARCHAR(100) NOT NULL,
    descricao TEXT,
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
) ENGINE=InnoDB;

CREATE TABLE roteiro_pontos (
    roteiro_id INT NOT NULL,
    ponto_id INT NOT NULL,
    ordem INT NOT NULL,
    PRIMARY KEY (roteiro_id, ponto_id),
    FOREIGN KEY (roteiro_id) REFERENCES roteiros(id),
    FOREIGN KEY (ponto_id) REFERENCES pontos_turisticos(id)
) ENGINE=InnoDB;

INSERT INTO categorias (nome) VALUES
('Praia'),
('Museu'),
('Parque'),
('Gastronomia');

SHOW TABLES;

SELECT
    p.id,
    p.nome,
    p.cidade,
    p.uf,
    ROUND(AVG(a.estrelas), 2) AS media_estrelas,
    COUNT(a.id) AS total_avaliacoes
FROM pontos_turisticos p
LEFT JOIN avaliacoes a
    ON p.id = a.ponto_id
WHERE p.aprovado = TRUE
GROUP BY p.id, p.nome, p.cidade, p.uf
ORDER BY media_estrelas DESC;