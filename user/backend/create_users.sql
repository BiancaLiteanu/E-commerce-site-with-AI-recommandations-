-- Tabela principala de utilizatori
-- username si email sunt UNIQUE - nu pot exista doua conturi cu aceleasi date
-- password stocheaza hash bcrypt (255 caractere e suficient pentru orice algoritm actual)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
