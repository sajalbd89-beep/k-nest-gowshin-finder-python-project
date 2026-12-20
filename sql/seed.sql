-- K-Nest seed data. FICTIONAL demo rooms and sample exchange rates only.

INSERT INTO areas (name, university) VALUES
  ('Hwayang-dong', 'Konkuk'),
  ('Neung-dong', 'Konkuk'),
  ('Jayang-dong', 'Konkuk'),
  ('Gunja-dong', 'Sejong'),
  ('Wangsimni', 'Hanyang'),
  ('Sinchon', 'Yonsei'),
  ('Hongdae', 'Hongik'),
  ('Anam-dong', 'Korea'),
  ('Hoegi', 'Kyung Hee');

INSERT INTO listings (id, name, area, station, rent, deposit, minutes, room_type, gender, bangla, meals, utilities, min_stay, note, img, source) VALUES
  ('G001', 'Hwayang Maru Goshiwon', 'Hwayang-dong', 'Konkuk Univ. Stn (Line 2/7)', 380000, 0, 7, 'Standard', 'Any', 1, 1, 1, 1, 'Free rice and kimchi. Staff can speak a little Bangla.', 1, 'sample'),
  ('G002', 'Ilgam Stay', 'Hwayang-dong', 'Konkuk Univ. Stn (Line 2/7)', 450000, 100000, 6, 'Window', 'Any', 0, 0, 1, 1, 'Window faces the street. Quiet after 10 pm.', 2, 'sample'),
  ('G003', 'Neung-dong Green House', 'Neung-dong', 'Children''s Grand Park Stn (Line 7)', 340000, 0, 12, 'Standard', 'Male only', 0, 1, 1, 1, 'Cheapest near the park. Shared kitchen.', 3, 'sample'),
  ('G004', 'Jayang Riverside Room', 'Jayang-dong', 'Jayang Stn (Line 7)', 420000, 100000, 9, 'Window', 'Female only', 1, 0, 1, 1, 'Female floor with a door code.', 4, 'sample'),
  ('G005', 'Konkuk Gate Goshiwon', 'Hwayang-dong', 'Konkuk Univ. Stn (Line 2/7)', 400000, 50000, 5, 'Standard', 'Any', 0, 1, 0, 1, 'Closest to the main gate.', 5, 'sample'),
  ('G006', 'Sky Nest Goshiwon', 'Hwayang-dong', 'Konkuk Univ. Stn (Line 2/7)', 560000, 200000, 6, 'Private bath', 'Any', 1, 1, 1, 3, 'Own bathroom. 3 month minimum.', 6, 'sample'),
  ('G007', 'Gunja Station Room', 'Gunja-dong', 'Gunja Stn (Line 5/7)', 360000, 0, 8, 'Standard', 'Any', 0, 1, 1, 1, 'Two lines nearby.', 1, 'sample'),
  ('G008', 'Gunja Window House', 'Gunja-dong', 'Gunja Stn (Line 5/7)', 430000, 100000, 10, 'Window', 'Female only', 0, 0, 1, 1, 'Bright rooms.', 2, 'sample'),
  ('G009', 'Wangsimni Hub Goshiwon', 'Wangsimni', 'Wangsimni Stn (Line 2/5)', 410000, 50000, 6, 'Standard', 'Any', 1, 1, 1, 1, 'Many foreign students live here.', 3, 'sample'),
  ('G010', 'Wangsimni Private Suite', 'Wangsimni', 'Wangsimni Stn (Line 2/5)', 590000, 300000, 7, 'Private bath', 'Any', 0, 0, 1, 6, 'Own bathroom and desk.', 4, 'sample'),
  ('G011', 'Sinchon Study Room', 'Sinchon', 'Sinchon Stn (Line 2)', 440000, 100000, 8, 'Standard', 'Any', 0, 1, 1, 1, 'Near cafes and libraries.', 5, 'sample'),
  ('G012', 'Sinchon Window Stay', 'Sinchon', 'Sinchon Stn (Line 2)', 500000, 150000, 6, 'Window', 'Female only', 1, 0, 1, 1, 'Bangla help on weekdays.', 6, 'sample'),
  ('G013', 'Hongdae Corner Room', 'Hongdae', 'Hongik Univ. Stn (Line 2)', 480000, 100000, 9, 'Standard', 'Any', 0, 0, 0, 1, 'Noisy at weekends.', 1, 'sample'),
  ('G014', 'Hongdae Private Bath', 'Hongdae', 'Hongik Univ. Stn (Line 2)', 640000, 300000, 5, 'Private bath', 'Any', 0, 1, 1, 3, 'Newly painted.', 2, 'sample'),
  ('G015', 'Anam Hill Goshiwon', 'Anam-dong', 'Anam Stn (Line 6)', 350000, 0, 10, 'Standard', 'Male only', 0, 1, 1, 1, 'Quiet hill street.', 3, 'sample'),
  ('G016', 'Anam Window Room', 'Anam-dong', 'Anam Stn (Line 6)', 420000, 100000, 7, 'Window', 'Any', 1, 0, 1, 1, 'Bangla speaking manager.', 4, 'sample'),
  ('G017', 'Hoegi Budget Stay', 'Hoegi', 'Hoegi Stn (Line 1)', 330000, 0, 11, 'Standard', 'Any', 0, 1, 1, 1, 'Low price near the bus stop.', 5, 'sample'),
  ('G018', 'Hoegi Garden Room', 'Hoegi', 'Hoegi Stn (Line 1)', 470000, 100000, 8, 'Window', 'Female only', 0, 0, 1, 1, 'Small garden at the back.', 6, 'sample'),
  ('G019', 'Konkuk Station Nest', 'Hwayang-dong', 'Konkuk Univ. Stn (Line 2/7)', 520000, 200000, 4, 'Private bath', 'Any', 1, 1, 1, 1, 'Fits one student. 4 minutes to campus.', 1, 'sample'),
  ('G020', 'Hwayang Budget Room', 'Hwayang-dong', 'Konkuk Univ. Stn (Line 2/7)', 310000, 0, 13, 'Standard', 'Male only', 0, 0, 0, 1, 'Lowest price in this list. Shared bathroom.', 2, 'sample');

INSERT INTO rates (pair, value, updated, version) VALUES
  ('USD_KRW', 1400, 'sample', 1),
  ('BDT_USD', 122, 'sample', 1);
