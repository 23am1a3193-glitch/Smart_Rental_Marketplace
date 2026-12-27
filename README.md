# RentLink – Smart Rental Marketplace (updated local prototype)

React + Vite, Flask, SQLite, Leaflet/OpenStreetMap. Upload JPG/PNG/WebP photos (up to 6 MB, 16 MP), browse, use browser location, list items, request bookings and view booking status. Sample listings use category illustrations; new listings can have real uploaded photos.

## Windows VS Code setup
Extract ZIP and open the RentLink folder. Install Python 3.10+ and Node.js 18+ (a supported current LTS is recommended).

Terminal 1 (from RentLink):
```
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
Keep running. Flask listens on port 5000.

Terminal 2 (from RentLink):
```
cd frontend
npm.cmd install
npm.cmd run dev
```
Open the localhost URL printed by Vite (usually http://localhost:5173). Keep both terminals running. If port 5000 is already in use, stop the old backend first. Do not open the Flask root as the app.

## Try it
Browse sample listings. Allow location in browser site settings and Windows location settings; geolocation requires localhost or HTTPS and may be unavailable. If blocked, allow and retry. GPS gives coordinates, not an automatic street address. Listing owners enter area and pickup coordinates or use current location. Maps need internet. Distances are straight-line estimates. Upload a photo in List item, publish, then request a booking. My bookings shows requests made in this browser; Owner demo allows approving/rejecting and marking returned. Refresh My bookings to see changes. Pending and approved bookings block overlapping dates; end date inclusive. Booking IDs are saved in browser local storage.

## Limitations
Local demo only. No authentication or real role separation: the owner demo and booking API expose all bookings, and local storage is not secure identity. Do not deploy publicly or enter sensitive personal data. No payments or AI model. Sample data is fictional. Photos stored in backend/uploads; database in backend/rentlink.db. Existing database schema is migrated to add an image field. Back up before replacing an older project; to retain old data copy backend/rentlink.db and uploads if present into the new backend while stopped. To reset demo delete the database while stopped. If backend URL differs, set VITE_API_URL in frontend/.env including /api.

## Expanded catalogue edition
29 sample listings across all nine categories, with individual emoji-style SVG illustrations (not product photos). Owners can upload actual photos for new listings. Sample locations and prices are fictional. The catalogue is added once on first backend startup, including when an existing compatible database is used. Back up your database and uploads before upgrading.

## Vehicle edition
Vehicles category includes motorcycles, scooters, cars, SUVs, electric vehicles, bicycles, vans, pickup trucks, auto rickshaws and minibuses. Illustrations are local SVG drawings, not photographs. New listings support photo uploads. Catalog v2 adds missing demo listings without deleting existing data. Back up your database and uploads before replacing a project. This is a local demo, not a production service.
