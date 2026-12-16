export default function Card({ icon, title, description }) {
  return (
    <div className="bg-white rounded-lg shadow-lg p-6 w-full max-w-sm flex flex-col justify-between">
      <div>
        <div className="text-black text-5xl mb-4">{icon}</div>
        <h2 className="text-xl font-bold mb-2">{title}</h2>
        <p className="text-gray-700 text-sm">{description}</p>
      </div>
      <div className="mt-6">
        <span className="text-black text-2xl">→</span>
      </div>
    </div>
  );
}   