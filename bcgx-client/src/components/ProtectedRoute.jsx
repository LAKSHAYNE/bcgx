import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children,requireAdmin = false }) {
  const token = localStorage.getItem("token");
  const { user } = useAuth();
  console.log("ProtectedRoute user:", user);

  if (!token) {
    return <Navigate to="/" />;
  }
  if (requireAdmin && !user?.permissions?.includes("ADMIN"))
    return <Navigate to="/home" />;

  try {
    const payloadBase64 = token.split(".")[1];
    const decodedPayload = JSON.parse(atob(payloadBase64));

    const isExpired = decodedPayload.exp * 1000 < Date.now();

    if (isExpired) {
      localStorage.removeItem("token");
      return <Navigate to="/" />;
    }
  } catch (error) {
    console.error("Invalid token", error);
    localStorage.removeItem("token");
    return <Navigate to="/" />;
  }

  return children;
}

