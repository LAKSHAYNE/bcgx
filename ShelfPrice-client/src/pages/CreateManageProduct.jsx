import React, { useState, useEffect } from 'react';
import { Eye, Edit, Trash2, Plus, Filter, Search, ArrowLeft } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import AddProductModal from '../components/CreateProductModal';
import ForecastChartModal from '../components/ForecastChartModal';
import api from '../api/graft';
import { useNavigate } from 'react-router-dom';

const ProductManagementPage = () => {
    const [products, setProducts] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [searchTerm, setSearchTerm] = useState('');
    const [selectedCategory, setSelectedCategory] = useState('All');
    const [selectedProducts, setSelectedProducts] = useState([]);
    const [showModal, setShowModal] = useState(false);
    const [demandForecastEnabled, setDemandForecastEnabled] = useState(false);
    const [forecastData, setForecastData] = useState([]);
    const { user } = useAuth();
    const navigate = useNavigate();

    const handleDelete = async (id) => {
        try {
            await api.deleteProduct(id);

            // Refresh table
            fetchProducts();
        } catch (error) {
            console.error("Error deleting product:", error);
        }
    };

    const handlePriceOptimisations = async () => {
        try {
            const products_name = selectedProducts.map(id => products.find(p => p.product_id === id).name);
            const data = await api.demandForecast(products_name);
            let mapping = {}
            for (const item of data){
                mapping[item.product_id]= item.optimized_price;
            }
            setProducts(products.map(product => mapping[product.product_id] ? { ...product, optimized_price: mapping[product.product_id] } : product));
            console.log("optimised price Forecast data:", products,mapping);
        } catch (err) {
            console.error("Error fetching forecast data:", err);
            setError(err.message);
        }
    };

    const forcastProducts = async () => {
        try {
            const products_name = selectedProducts.map(id => products.find(p => p.product_id === id).name);
            const data = await api.demandForecast(products_name);
            console.log("Forecast data:", data);
            setForecastData(data);
            setDemandForecastEnabled(true);
        } catch (err) {
            console.error("Error fetching forecast data:", err);
            setError(err.message);
        }
    };


    const fetchProducts = async () => {
        try {
            const data = await api.listProducts();
            setProducts(data);
        } catch (err) {
            setError(err.message);
            // Fallback data for demonstration
        } finally {
            setLoading(false);
        }
    };

    // Fetch products from API
    useEffect(() => {
        fetchProducts();
    }, []);

    // Get unique categories
    const categories = ['All', ...new Set(products.map(product => product.category))];

    // Filter products
    const filteredProducts = products.filter(product => {
        const matchesSearch = product.name.toLowerCase().includes(searchTerm.toLowerCase());
        const matchesCategory = selectedCategory === 'All' || product.category === selectedCategory;
        return matchesSearch && matchesCategory;
    });

    // Handle product selection
    const handleProductSelect = (productId) => {
        setSelectedProducts(prev =>
            prev.includes(productId)
                ? prev.filter(id => id !== productId)
                : [...prev, productId]
        );
    };

    // Handle select all
    const handleSelectAll = () => {
        if (selectedProducts.length === filteredProducts.length) {
            setSelectedProducts([]);
        } else {
            setSelectedProducts(filteredProducts.map(p => p.product_id));
        }
    };

    if (loading) {
        return (
            <div className="min-h-screen bg-gray-900 flex items-center justify-center">
                <div className="text-white text-lg">Loading products...</div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-light text-white">
            {showModal && (
                <AddProductModal
                    onClose={() => setShowModal(false)}
                    onSuccess={() => {
                        console.log("Product added successfully");
                        fetchProducts();
                    }}
                />
            )}
            {demandForecastEnabled && (
                <ForecastChartModal open={true} handleClose={()=>setDemandForecastEnabled(false)} productData={forecastData}/>
            )}
            <div className="bg-light border-b border-dark px-6 py-4">
                <div className="flex items-center justify-between ">
                    <div className="flex items-center space-x-4">
                        <button onClick={()=>navigate('/home')} className="text-gray-400 hover:text-white">
                            <ArrowLeft size={20} />
                        </button>
                        <div>
                            <h1 className="text-xl font-semibold text-white">Create and Manage Product</h1>
                            <div className="flex items-center mt-1">
                                <span className="text-sm text-gray-400">Price Optimization Tool</span>
                                <div className="ml-4 flex items-center space-x-2">
                                    <span className="text-sm text-gray-400">With Demand Forecast</span>
                                    <div
                                        className={`w-10 h-5 rounded-full p-1 cursor-pointer transition-colors duration-200 ${demandForecastEnabled ? 'bg-emerald-500' : 'bg-gray-600'
                                            }`}
                                        onClick={() => setDemandForecastEnabled(!demandForecastEnabled)}
                                    >
                                        <div
                                            className={`w-3 h-3 bg-white rounded-full transition-transform duration-200 ${demandForecastEnabled ? 'translate-x-5' : 'translate-x-0'
                                                }`}
                                        />
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div className="text-sm text-gray-400">
                        Welcome, <span className="text-emerald-400">{user?.user?.name}</span>
                    </div>
                </div>
            </div>

            <div className="px-6 py-4 bg-dark">
                <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                        <div className="relative">
                            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" size={16} />
                            <input
                                type="text"
                                placeholder="Search"
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                className="pl-10 pr-4 py-2  border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:border-emerald-500 w-64"
                            />
                        </div>
                        <div className="flex items-center space-x-2">
                            <span className="text-sm text-gray-400">Category:</span>
                            <select
                                value={selectedCategory}
                                onChange={(e) => setSelectedCategory(e.target.value)}
                                className=" border border-gray-600 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
                            >
                                {categories.map(category => (
                                    <option key={category} value={category}>{category}</option>
                                ))}
                            </select>
                        </div>
                        {/* <button className="flex items-center space-x-2 px-3 py-2 border border-gray-600 rounded-lg text-gray-400 hover:text-white hover:border-dark">
                            <Filter size={16} />
                            <span>Filter</span>
                        </button> */}
                    </div>
                    <div className="flex items-center space-x-3">
                        <button onClick={() => setShowModal(true)} className="flex items-center space-x-2 px-4 py-2 bg-emerald-500 hover:bg-emerald-600 rounded-lg text-black font-medium transition-colors">
                            <Plus size={16} />
                            <span>Add New Products</span>
                        </button>
                        <button onClick={forcastProducts} className="px-4 py-2 bg-dark hover:bg-gray-600 rounded-lg text-white font-medium transition-colors">
                            Demand Forecast
                        </button>
                        <button onClick={handlePriceOptimisations} className="px-4 py-2 bg-dark hover:bg-gray-600 rounded-lg text-white font-medium transition-colors">
                            Price Optimisations
                        </button>
                    </div>
                </div>
            </div>

            {error && (
                <div className="mx-6 mt-4 p-3 bg-red-900/50 border border-red-700 rounded-lg text-red-200">
                    Error loading products: {error}. Showing sample data.
                </div>
            )}

            <div className="p-6">
                <div className=" rounded-lg overflow-hidden">
                    <table className="w-full">
                        <thead className="bg-dark">
                            <tr>
                                <th className="p-4 text-left">
                                    <input
                                        type="checkbox"
                                        checked={selectedProducts.length === filteredProducts.length && filteredProducts.length > 0}
                                        onChange={handleSelectAll}
                                        className="rounded border-dark bg-dark text-emerald-500 focus:ring-emerald-500"
                                    />
                                </th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Product Name</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Product Category</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Cost Price</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Selling Price</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Description</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Available Stock</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Units Sold</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Price Optimisations</th>
                                <th className="p-4 text-left text-sm font-medium text-gray-300">Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredProducts.map((product, index) => (
                                <tr key={product.product_id} className={`border-t border-dark ${index % 2 === 0 ? 'bg-gray-300' : 'bg-white'}`}>
                                    <td className="p-4">
                                        <input
                                            type="checkbox"
                                            checked={selectedProducts.includes(product.product_id)}
                                            onChange={() => handleProductSelect(product.product_id)}
                                            className="rounded border-dark bg-dark text-emerald-500 focus:ring-emerald-500"
                                        />
                                    </td>
                                    <td className="p-4 text-black font-medium">{product.name}</td>
                                    <td className="p-4 text-black">{product.category}</td>
                                    <td className="p-4 text-black">$ {parseFloat(product.cost_price).toFixed(2)}</td>
                                    <td className="p-4 text-black">$ {parseFloat(product.selling_price).toFixed(2)}</td>
                                    <td className="p-4 text-black max-w-xs truncate">{product.description}</td>
                                    <td className="p-4 text-black">{product.stock_available?.toLocaleString()}</td>
                                    <td className="p-4 text-black">{product.units_sold?.toLocaleString()}</td>
                                    <td className="p-4 text-black">{product.optimized_price && product.optimized_price?.toLocaleString()}</td>
                                    <td className="p-4">
                                        <div className="flex items-center space-x-2">
                                            <button className="p-1 text-gray-400 hover:text-emerald-400 transition-colors">
                                                <Eye size={16} />
                                            </button>
                                            <button className="p-1 text-gray-400 hover:text-blue-400 transition-colors">
                                                <Edit size={16} />
                                            </button>
                                            <button onClick={() => handleDelete(product.product_id)} className="p-1 text-gray-400 hover:text-red-400 transition-colors">
                                                <Trash2 size={16} />
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>

                    {filteredProducts.length === 0 && (
                        <div className="p-8 text-center text-gray-400">
                            No products found matching your criteria.
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default ProductManagementPage;