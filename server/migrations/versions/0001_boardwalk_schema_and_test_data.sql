DO $$ BEGIN
  CREATE TYPE public.user_roles AS ENUM ('admin', 'manager');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE TYPE public.room_status AS ENUM ('available', 'occupied');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE TYPE public.payment_status AS ENUM ('pending', 'completed', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE TYPE public.payment_methods AS ENUM ('mpesa', 'cash', 'bank');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE TYPE public.notification_status AS ENUM ('pending', 'sent', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS public.users (
  id SERIAL PRIMARY KEY,
  auth_user_id VARCHAR(36) UNIQUE,
  username VARCHAR(255) NOT NULL UNIQUE,
  email VARCHAR(255) NOT NULL UNIQUE,
  role public.user_roles NOT NULL DEFAULT 'manager',
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.rooms (
  id SERIAL PRIMARY KEY,
  room_number VARCHAR(4) NOT NULL UNIQUE,
  capacity INTEGER NOT NULL DEFAULT 1,
  default_rent NUMERIC(10, 2) NOT NULL,
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
  status public.room_status NOT NULL DEFAULT 'available'
);

CREATE TABLE IF NOT EXISTS public.tenants (
  id SERIAL PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  phone VARCHAR(20),
  national_id VARCHAR(10) NOT NULL UNIQUE,
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.occupancies (
  id SERIAL PRIMARY KEY,
  tenant_id INTEGER NOT NULL REFERENCES public.tenants(id),
  room_id INTEGER NOT NULL REFERENCES public.rooms(id),
  agreed_rent NUMERIC(10, 2) NOT NULL,
  damages_or_dues NUMERIC(10, 2) DEFAULT 0.0,
  damages_reason VARCHAR(255),
  start_date DATE NOT NULL,
  end_date DATE,
  check_in_notes VARCHAR(255),
  check_out_notes VARCHAR(255),
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.monthly_charges (
  id SERIAL PRIMARY KEY,
  occupancy_id INTEGER NOT NULL REFERENCES public.occupancies(id),
  rent_amount NUMERIC(10, 2) NOT NULL,
  water_bill NUMERIC(10, 2) NOT NULL,
  month INTEGER NOT NULL DEFAULT EXTRACT(MONTH FROM now()),
  year INTEGER NOT NULL,
  charge_date DATE NOT NULL,
  total_amount NUMERIC(10, 2),
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now(),
  CONSTRAINT unique_monthly_charge UNIQUE (occupancy_id, month, year)
);

CREATE TABLE IF NOT EXISTS public.payments (
  id SERIAL PRIMARY KEY,
  tenant_id INTEGER NOT NULL REFERENCES public.tenants(id),
  monthly_charge_id INTEGER NOT NULL REFERENCES public.monthly_charges(id),
  status public.payment_status NOT NULL DEFAULT 'pending',
  amount NUMERIC(10, 2) NOT NULL,
  method public.payment_methods,
  mpesa_receipt VARCHAR(100),
  payment_date DATE NOT NULL,
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.notifications (
  id SERIAL PRIMARY KEY,
  occupancy_id INTEGER REFERENCES public.occupancies(id),
  message VARCHAR(255),
  sent_at TIMESTAMP WITHOUT TIME ZONE,
  status public.notification_status
);

CREATE TABLE IF NOT EXISTS public.token_blacklist (
  id SERIAL PRIMARY KEY,
  token TEXT NOT NULL,
  created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now()
);

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.rooms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.occupancies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.monthly_charges ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.token_blacklist ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE
  public.users, public.rooms, public.tenants, public.occupancies,
  public.monthly_charges, public.payments, public.notifications, public.token_blacklist
FROM PUBLIC, anon, authenticated;

REVOKE ALL ON SEQUENCE
  public.users_id_seq, public.rooms_id_seq, public.tenants_id_seq,
  public.occupancies_id_seq, public.monthly_charges_id_seq, public.payments_id_seq,
  public.notifications_id_seq, public.token_blacklist_id_seq
FROM PUBLIC, anon, authenticated;
