The 3D gallery in gallery.js is written and must be used as it is. Do not rewrite or replace it.
1. Copy gallery.js to portfolio/static/portfolio/js/gallery.js.
2. On the Art Gallery page only, replace the card grid with <div id="gallery"></div>.
3. In the view, build a list from published artworks in admin order with keys: id, title, image (original or optimized URL), category, skills, description, price, size, year, status, interestUrl (the existing interest form with the artwork preselected; build that form if missing).
4. Pass it with {{ artworks|json_script:"gallery-data" }}, add the same import map as demo.html, then call mountGallery(document.getElementById('gallery'), JSON.parse(document.getElementById('gallery-data').textContent)).
5. Home page "Selected work" cards: show whole images (object-fit: contain) and open the same artwork details when clicked.
6. Open the gallery page, confirm there are no console errors or 404s, and report honestly what you could not test.
7. Afterwards, without changing how it behaves, let admin set the gallery colours and walking speed (they are fixed in gallery.js for now).
