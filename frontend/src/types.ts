export type Role = "ADMIN" | "DOCTOR" | "RECEPTIONIST";

export type Account = {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  status: string;
  specialty: string | null;
  license_number: string | null;
  created_at: string;
};

export type Page<T> = {
  items: T[];
  page: number;
  page_size: number;
  total: number;
};

export type Patient = {
  id: string;
  code: string;
  given_name: string;
  family_name: string;
  full_name: string;
  birth_date: string;
  sex: string;
  phone: string;
  email: string | null;
  address: string;
  status: string;
  created_at: string;
};

export type Appointment = {
  id: string;
  patient_id: string;
  patient_code: string;
  patient_name: string;
  doctor_id: string;
  doctor_name: string;
  starts_at: string;
  ends_at: string;
  status: string;
  reason: string;
  version: number;
};

export type AppointmentStats = {
  total: number;
  by_status: Record<string, number>;
};

export type RecordMeta = {
  id: string;
  patient_id: string;
  patient_code: string;
  patient_name: string;
  responsible_doctor_id: string;
  created_at: string;
  status: string;
  entry_count: number;
};

export type ClinicalEntry = {
  id: string;
  author_id: string;
  note: string;
  symptoms: string[];
  diagnoses: string[];
  created_at: string;
};

export type Notice = {
  id: string;
  event_id: string;
  event_type: string;
  title: string;
  body: string;
  created_at: string;
  read_at: string | null;
};
