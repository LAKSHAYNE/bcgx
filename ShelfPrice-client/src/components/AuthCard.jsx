export default function AuthCard({ title, children }) {
  return (
    <div className="flex items-center justify-center min-h-screen bg-dark">
      <div className="bg-light rounded-lg shadow-lg w-full max-w-md p-8">
        <h1 className="text-2xl font-bold text-dark mb-6 text-primary">{title}</h1>
        {children}
      </div>
    </div>
  );
}