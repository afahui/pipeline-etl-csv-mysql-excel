-- Criar banco de dados (caso não exista)
CREATE DATABASE IF NOT EXISTS empresa;
USE empresa;

-- Criar tabela de clientes
CREATE TABLE clientes (
    cliente_id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    telefone VARCHAR(20),
    cidade VARCHAR(100),
    estado VARCHAR(50),
    regiao VARCHAR(50),
    data_cadastro DATE DEFAULT CURRENT_DATE
);

-- Inserir dados fictícios
INSERT INTO clientes (nome, email, telefone, cidade, estado, regiao) VALUES
('Ana Silva', 'ana.silva@email.com', '11987654321', 'São Paulo', 'SP', 'Sudeste'),
('Bruno Oliveira', 'bruno.oliveira@email.com', '21999887766', 'Rio de Janeiro', 'RJ', 'Sudeste'),
('Carla Souza', 'carla.souza@email.com', '31988887777', 'Belo Horizonte', 'MG', 'Sudeste'),
('Diego Lima', 'diego.lima@email.com', '51977778888', 'Porto Alegre', 'RS', 'Sul'),
('Eliane Santos', 'eliane.santos@email.com', '47966665555', 'Florianópolis', 'SC', 'Sul'),
('Felipe Mendes', 'felipe.mendes@email.com', '81955554444', 'Recife', 'PE', 'Nordeste'),
('Gustavo Nunes', 'gustavo.nunes@email.com', '71944443333', 'Salvador', 'BA', 'Nordeste'),
('Helena Rocha', 'helena.rocha@email.com', '61933332222', 'Brasília', 'DF', 'Centro-Oeste'),
('Igor Ferreira', 'igor.ferreira@email.com', '62922221111', 'Goiânia', 'GO', 'Centro-Oeste'),
('Julia Almeida', 'julia.almeida@email.com', '92911110000', 'Manaus', 'AM', 'Norte');
