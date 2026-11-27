import Card from "./Card.jsx";

// Barcha kartalarni ko'rish: /?gallery=1
const cards = [];
for (const c of ["R", "Y", "G", "B"])
  for (const v of ["0", "5", "9", "skip", "reverse", "+2"]) cards.push({ c, v });
cards.push({ c: "W", v: "wild" }, { c: "W", v: "+4" });

export default function Gallery() {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 10, padding: 12 }}>
      {cards.map((c, i) => <Card key={i} card={c} />)}
      <Card back />
    </div>
  );
}
