const dialog = document.querySelector("[data-home-artwork-dialog]");
const content = document.querySelector("[data-home-artwork-content]");
const closeButton = document.querySelector("[data-home-detail-close]");
const dataElement = document.querySelector("#home-artwork-data");

if (dialog && content && closeButton && dataElement) {
  const artworks = JSON.parse(dataElement.textContent);
  const artworksById = new Map(artworks.map((artwork) => [String(artwork.id), artwork]));

  const addFact = (parent, label, value) => {
    if (!value) return;
    const fact = document.createElement("p");
    fact.className = "detail-fact";
    const strong = document.createElement("strong");
    strong.textContent = label;
    fact.append(strong, document.createTextNode(value));
    parent.append(fact);
  };

  document.querySelectorAll("[data-artwork-id]").forEach((card) => {
    card.addEventListener("click", () => {
      const artwork = artworksById.get(card.dataset.artworkId);
      if (!artwork) return;

      content.replaceChildren();
      const image = document.createElement("img");
      image.className = "detail-image";
      image.src = artwork.image;
      image.alt = artwork.title;
      const category = document.createElement("p");
      category.className = "detail-category";
      category.textContent = artwork.category;
      const title = document.createElement("h2");
      title.className = "detail-title";
      title.textContent = artwork.title;
      content.append(image, category, title);

      if (artwork.description) {
        const description = document.createElement("p");
        description.className = "detail-description";
        description.textContent = artwork.description;
        content.append(description);
      }

      const facts = document.createElement("div");
      facts.className = "detail-facts";
      addFact(facts, "Skills used", artwork.skills);
      addFact(facts, "Size", artwork.size);
      addFact(facts, "Year", artwork.year);
      addFact(facts, "Price", artwork.price ? `KSh ${artwork.price}` : "Price on request");
      addFact(facts, "Status", artwork.status);
      content.append(facts);

      if (!/sold|not for sale/i.test(artwork.status || "")) {
        const interest = document.createElement("a");
        interest.className = "button";
        interest.href = artwork.interestUrl;
        interest.textContent = "I'm interested in this piece";
        content.append(interest);
      }
      dialog.showModal();
    });
  });

  closeButton.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
}
