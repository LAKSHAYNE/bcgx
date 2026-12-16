import { FaChevronLeft, FaUserCircle, FaPlus, FaChartLine, FaFilter, FaSearch } from "react-icons/fa";
import { useNavigate } from "react-router-dom";

export default function ProductsHeader() {
  const navigate = useNavigate();

  return (
    <div className="bg-[#121826] text-white px-6 py-3 flex items-center justify-between rounded-t-lg shadow">
  {/* Left section */}
  <div className="flex items-center gap-4">
    {/* Back */}
    <button className="flex items-center gap-1 hover:text-teal-400 transition">
      <span className="text-lg">‹</span> Back
    </button>

    {/* Title */}
    <span className="text-lg font-semibold leading-none">
      Create and Manage Product
    </span>

    {/* Toggle */}
    <div className="flex items-center gap-2">
      <label className="relative inline-flex items-center cursor-pointer">
        <input type="checkbox" className="sr-only peer" />
        <div className="w-10 h-5 bg-gray-600 rounded-full peer-checked:bg-teal-500 transition"></div>
      </label>
      <span className="text-sm leading-none">With Demand Forecast</span>
    </div>

    {/* Search */}
    <div className="flex items-center bg-transparent border border-teal-500 rounded px-2 py-1">
      <svg className="w-4 h-4 text-gray-400" fill="currentColor" viewBox="0 0 20 20">
        <path
          fillRule="evenodd"
          d="M12.9 14.32a8 8 0 111.414-1.414l4.386 4.387a1 1 0 01-1.415 1.414l-4.385-4.387zM14 8a6 6 0 11-12 0 6 6 0 0112 0z"
          clipRule="evenodd"
        />
      </svg>
      <input
        type="text"
        placeholder="Search"
        className="bg-transparent text-white px-2 outline-none placeholder-gray-400"
      />
    </div>

    {/* Category Dropdown */}
    <select className="bg-transparent border border-teal-500 rounded px-3 py-1 text-white">
      <option>Stationary</option>
    </select>

    {/* Filter */}
    <button className="flex items-center gap-2 border border-teal-500 rounded px-3 py-1 hover:bg-teal-500 transition">
      <svg
        className="w-4 h-4"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
        viewBox="0 0 24 24"
      >
        <path d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2a1 1 0 01-.293.707L15 13.414V20a1 1 0 01-1.447.894l-4-2A1 1 0 019 18v-4.586L3.293 6.707A1 1 0 013 6V4z" />
      </svg>
      Filter
    </button>
  </div>

  {/* Right section */}
  <div className="flex items-center gap-4">
    <button className="flex items-center gap-2 bg-teal-500 px-4 py-2 rounded hover:bg-teal-600 transition">
      + Add New Products
    </button>
    <button className="flex items-center gap-2 border border-teal-500 px-4 py-2 rounded hover:bg-teal-500 transition">
      📈 Demand Forecast
    </button>
    <div className="flex items-center gap-2">
      <span className="text-sm">Welcome, <span className="text-teal-400">Amish Singh</span></span>
      <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
        <path
          fillRule="evenodd"
          d="M10 10a4 4 0 100-8 4 4 0 000 8zm-6 8a6 6 0 1112 0H4z"
          clipRule="evenodd"
        />
      </svg>
    </div>
  </div>
</div>

  );
}
