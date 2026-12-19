import Card from "../components/Card";
import { FaCubes, FaUsers, FaUserShield, FaChartBar } from "react-icons/fa"; // Added FaUserShield for admin card
import { useAuth } from "../context/AuthContext"; // Access user from context
import { Link } from "react-router-dom";
import { useNavigate } from "react-router-dom";

export default function Home() {
  const { user } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-800 to-black flex flex-col items-center p-6">
      <div onClick={()=>{localStorage.clear("token");navigate('/')}} className="cursor-pointer flex items-center text-left w-full justify-left">
        <h1 className=" text-white font-bold">Logout</h1>
      </div>
      <p className="text-primary text-3xl font-extrabold tracking-tight mt-8">ShelfPrice</p>
      <h1 className="text-white text-4xl font-bold mt-6">
        Price Optimization Tool
      </h1>
      <p className="text-gray-300 text-center max-w-xl mt-2">
        Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.
      </p>
      <div className="flex flex-col md:flex-row gap-6 mt-12">
        <Link to="/products">
          <Card
            icon={<FaCubes />}
            title="Create and Manage Product & Pricing Optimization"
            description="Lorem ipsum dolor sit amet, c labore et dolore magna"
          />
        </Link>

        <Link to="/analytics">
          <Card
            icon={<FaChartBar />}
            title="Analytics Dashboards"
            description="Ask a question about sales, pricing or demand and get a dashboard built on the full sales history. Save it or share it with your team."
          />
        </Link>

        {user?.permissions?.includes("ADMIN") && (
          <Link to="/permissions">
          <Card
            icon={<FaUserShield />}
            title="User Permissions"
            description="Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua."
          />
          </Link>
        )}
      </div>
    </div>
  );
}
