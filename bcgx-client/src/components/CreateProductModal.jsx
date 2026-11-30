import { useState } from "react";
import api from "../api/graft";

export default function AddProductModal({ onClose, onSuccess }) {
  const [form, setForm] = useState({
    name: "",
    description: "",
    cost_price: "",
    selling_price: "",
    category: "",
    stock_available: "",
    units_sold: "",
    customer_rating: 0,
    demand_forecast: 0,
    optimized_price: 0
  });

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async () => {
    try {
      await api.createProduct(form);
      onSuccess();
      onClose();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="fixed inset-0 flex justify-center items-center bg-black bg-opacity-50 z-50">
      <div
        className="bg-[var(--color-dark)] p-6 rounded-lg w-[500px] text-white"
      >
        {/* Header */}
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-lg font-semibold text-[var(--color-primary)]">
            Add New Products
          </h2>
          <button onClick={onClose} className="text-xl hover:text-[var(--color-primary)]">
            ×
          </button>
        </div>

        {/* Form */}
        <div className="space-y-4">
          <div>
            <label className="block mb-1">Product Name :</label>
            <input
              name="name"
              value={form.name}
              onChange={handleChange}
              placeholder="Enter Product Name"
              className="w-full bg-[var(--color-light)] p-2 rounded outline-none"
            />
          </div>

          <div>
            <label className="block mb-1">Product Category :</label>
            <input
              name="category"
              value={form.category}
              onChange={handleChange}
              placeholder="Enter Product Category"
              className="w-full bg-[var(--color-light)] p-2 rounded outline-none"
            />
          </div>

          <div className="flex gap-4">
            <div className="flex-1">
              <label className="block mb-1">Cost Price :</label>
              <input
                name="cost_price"
                value={form.cost_price}
                onChange={handleChange}
                placeholder="xx,xxx,xxx"
                className="w-full bg-[var(--color-light)] p-2 rounded outline-none"
              />
            </div>
            <div className="flex-1">
              <label className="block mb-1">Selling Price :</label>
              <input
                name="selling_price"
                value={form.selling_price}
                onChange={handleChange}
                placeholder="xx,xxx,xxx"
                className="w-full bg-[var(--color-light)] p-2 rounded outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block mb-1">Description :</label>
            <textarea
              name="description"
              value={form.description}
              onChange={handleChange}
              placeholder="Enter Description"
              className="w-full bg-[var(--color-light)] p-2 rounded outline-none h-24"
            />
          </div>

          <div className="flex gap-4">
            <div className="flex-1">
              <label className="block mb-1">Available Stock :</label>
              <input
                name="stock_available"
                value={form.stock_available}
                onChange={handleChange}
                placeholder="xx,xxx,xxx"
                className="w-full bg-[var(--color-light)] p-2 rounded outline-none"
              />
            </div>
            <div className="flex-1">
              <label className="block mb-1">Units Sold :</label>
              <input
                name="units_sold"
                value={form.units_sold}
                onChange={handleChange}
                placeholder="xx,xxx,xxx"
                className="w-full bg-[var(--color-light)] p-2 rounded outline-none"
              />
            </div>
          </div>
        </div>

        {/* Buttons */}
        <div className="flex justify-end gap-4 mt-6">
          <button
            onClick={onClose}
            className="border border-[var(--color-primary)] text-[var(--color-primary)] px-4 py-1 rounded"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            className="bg-[var(--color-primary)] text-black px-4 py-1 rounded"
          >
            Add
          </button>
        </div>
      </div>
    </div>
  );
}
