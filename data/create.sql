CREATE DATABASE IF NOT EXISTS natah CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'natah'@'localhost';
ALTER USER 'natah'@'localhost'
  IDENTIFIED VIA mysql_native_password USING PASSWORD('ton_mot_de_passe');
GRANT ALL PRIVILEGES ON natah.* TO 'natah'@'localhost';
SHOW DATABASES;