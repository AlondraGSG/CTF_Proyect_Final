CREATE USER medicore_auth WITH PASSWORD 'local-auth-password';
CREATE USER medicore_patients WITH PASSWORD 'local-patients-password';
CREATE USER medicore_appointments WITH PASSWORD 'local-appointments-password';
CREATE USER medicore_records WITH PASSWORD 'local-records-password';
CREATE USER medicore_notifications WITH PASSWORD 'local-notifications-password';

CREATE DATABASE medicore_auth OWNER medicore_auth;
CREATE DATABASE medicore_patients OWNER medicore_patients;
CREATE DATABASE medicore_appointments OWNER medicore_appointments;
CREATE DATABASE medicore_records OWNER medicore_records;
CREATE DATABASE medicore_notifications OWNER medicore_notifications;
