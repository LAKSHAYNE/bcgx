export default function Button({ children, onClick, type = "button" }) {
  return (
    <button
      type={type}
      onClick={onClick}
      className="mt-4 w-full bg-primary text-dark font-semibold py-2 rounded-lg hover:opacity-90 transition hover:cursor-pointer"
    >
      {children}
    </button>
  );
}
