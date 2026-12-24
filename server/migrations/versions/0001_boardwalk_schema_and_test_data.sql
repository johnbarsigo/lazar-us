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
  room_number VARCHAR(3) NOT NULL UNIQUE,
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

INSERT INTO public.rooms (room_number, capacity, default_rent, status)
VALUES
  ('101', 2, 5500.00, 'occupied'),
  ('102', 1, 7000.00, 'occupied'),
  ('201', 2, 8000.00, 'available')
ON CONFLICT (room_number) DO NOTHING;

INSERT INTO public.tenants (name, email, phone, national_id)
VALUES
  ('V0 Test Tenant One', 'tenant-one@boardwalk.test', '07000000001', 'V0TEST0001'),
  ('V0 Test Tenant Two', 'tenant-two@boardwalk.test', '07000000002', 'V0TEST0002')
ON CONFLICT DO NOTHING;

INSERT INTO public.occupancies (tenant_id, room_id, agreed_rent, start_date, check_in_notes)
SELECT t.id, r.id, 5500.00, DATE '2026-10-01', 'Synthetic V0 route-test fixture'
FROM public.tenants t CROSS JOIN public.rooms r
WHERE t.email = 'tenant-one@boardwalk.test' AND r.room_number = '101'
  AND NOT EXISTS (
    SELECT 1 FROM public.occupancies o
    WHERE o.tenant_id = t.id AND o.room_id = r.id AND o.start_date = DATE '2026-10-01'
  );

INSERT INTO public.occupancies (tenant_id, room_id, agreed_rent, start_date, check_in_notes)
SELECT t.id, r.id, 7000.00, DATE '2026-11-01', 'Synthetic V0 route-test fixture'
FROM public.tenants t CROSS JOIN public.rooms r
WHERE t.email = 'tenant-two@boardwalk.test' AND r.room_number = '102'
  AND NOT EXISTS (
    SELECT 1 FROM public.occupancies o
    WHERE o.tenant_id = t.id AND o.room_id = r.id AND o.start_date = DATE '2026-11-01'
  );

INSERT INTO public.monthly_charges (occupancy_id, rent_amount, water_bill, month, year, charge_date, total_amount)
SELECT o.id, o.agreed_rent, 250.00, 12, 2026, DATE '2026-12-01', o.agreed_rent + 250.00
FROM public.occupancies o
JOIN public.tenants t ON t.id = o.tenant_id
WHERE t.email IN ('tenant-one@boardwalk.test', 'tenant-two@boardwalk.test')
ON CONFLICT (occupancy_id, month, year) DO NOTHING;

INSERT INTO public.payments (tenant_id, monthly_charge_id, status, amount, method, mpesa_receipt, payment_date)
SELECT t.id, c.id, 'completed', 3000.00, 'cash', 'V0TEST-PAYMENT-001', DATE '2026-12-10'
FROM public.tenants t
JOIN public.occupancies o ON o.tenant_id = t.id
JOIN public.monthly_charges c ON c.occupancy_id = o.id AND c.month = 12 AND c.year = 2026
WHERE t.email = 'tenant-one@boardwalk.test'
  AND NOT EXISTS (SELECT 1 FROM public.payments p WHERE p.mpesa_receipt = 'V0TEST-PAYMENT-001');

INSERT INTO public.payments (tenant_id, monthly_charge_id, status, amount, method, payment_date)
SELECT t.id, c.id, 'pending', 1000.00, 'bank', DATE '2026-12-12'
FROM public.tenants t
JOIN public.occupancies o ON o.tenant_id = t.id
JOIN public.monthly_charges c ON c.occupancy_id = o.id AND c.month = 12 AND c.year = 2026
WHERE t.email = 'tenant-two@boardwalk.test'
  AND NOT EXISTS (
    SELECT 1 FROM public.payments p
    WHERE p.monthly_charge_id = c.id AND p.status = 'pending' AND p.amount = 1000.00
  );

INSERT INTO public.notifications (occupancy_id, message, sent_at, status)
SELECT o.id, 'V0 test fixture: December rent reminder', TIMESTAMP '2026-12-05 09:00:00', 'sent'
FROM public.occupancies o
JOIN public.tenants t ON t.id = o.tenant_id
WHERE t.email = 'tenant-one@boardwalk.test'
  AND NOT EXISTS (
    SELECT 1 FROM public.notifications n
    WHERE n.occupancy_id = o.id AND n.message = 'V0 test fixture: December rent reminder'
  );

INSERT INTO public.notifications (occupancy_id, message, sent_at, status)
SELECT o.id, 'V0 test fixture: payment follow-up', TIMESTAMP '2026-12-12 09:00:00', 'pending'
FROM public.occupancies o
JOIN public.tenants t ON t.id = o.tenant_id
WHERE t.email = 'tenant-two@boardwalk.test'
  AND NOT EXISTS (
    SELECT 1 FROM public.notifications n
    WHERE n.occupancy_id = o.id AND n.message = 'V0 test fixture: payment follow-up'
  );
