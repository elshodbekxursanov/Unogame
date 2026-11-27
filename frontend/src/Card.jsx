const LABEL = { skip: "⊘", reverse: "⇄", "+2": "+2", wild: "★", "+4": "+4" };

export default function Card({ card, onClick, disabled, small, back }) {
  if (back) return <div className={`card back ${small ? "small" : ""}`}>UNO</div>;
  const label = LABEL[card.v] ?? card.v;
  return (
    <button
      className={`card c-${card.c} ${small ? "small" : ""} ${disabled ? "dim" : ""}`}
      onClick={onClick}
      disabled={disabled && !onClick}
    >
      <span className="corner">{label}</span>
      <span className="mid">{label}</span>
    </button>
  );
}
