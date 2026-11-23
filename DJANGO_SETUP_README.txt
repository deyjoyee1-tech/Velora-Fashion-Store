VELORA DJANGO - UPDATED PROJECT

IMPORTANT: Keep a backup of your current folder before replacing it.

1. Extract this ZIP. Copy the updated project files into your existing velora_Django folder, allowing overwrite. Keep your existing db.sqlite3.
2. Open VS Code terminal in the velora_Django folder.
3. Run this command (same Python path used on your laptop):
   & "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" manage.py migrate
4. Start the server:
   & "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" manage.py runserver
5. Open http://127.0.0.1:8000/
6. Shop: http://127.0.0.1:8000/shop/
   Admin: http://127.0.0.1:8000/admin/

Customer features included: shop/category/search, product details, registration, login/logout, database cart, database wishlist, checkout (Cash on Delivery or clearly labelled demo payment), order confirmation and order list. Admin can manage products and update order statuses.

Product images: In Django Admin, set Image path to a file path inside static/, e.g. images/shirt1.jpg. Or enter an Image URL. Local images in the project are already in static/images/.

NOTE: Online payment is a demonstration only; no payment gateway is connected and no money is charged. Email verification, real email sending, online payment gateway, order cancellation UI and delivery tracking integration are not included yet.
