import { useState } from "react";
import api from "../api/graft";
import Button from "../components/Button";
import Input from "../components/Input";

export default function PermissionsPage() {
  const [userId, setUserId] = useState("");
  const [permission, setPermission] = useState("");

  const handleUpdatePermission = async (e) => {
    e.preventDefault();

    try {
      await api.addPermission(userId, permission);

      alert("Permission updated successfully");
      setUserId("");
      setPermission("");
    } catch (error) {
      console.error(error);
      alert(error?.message || "Failed to update permission");
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-800 to-black flex flex-col items-center p-6 text-white">
      <h1 className="text-3xl font-bold mb-6">Update User Permissions</h1>
      <form
        onSubmit={handleUpdatePermission}
        className="bg-gray-900 p-6 rounded-lg shadow-lg w-full max-w-md"
      >
        <Input
          label="User ID"
          type="number"
          value={userId}
          onChange={(e) => setUserId(e.target.value)}
          placeholder="Enter user ID"
        />
        <Input
          label="Permission Name"
          type="text"
          value={permission}
          onChange={(e) => setPermission(e.target.value)}
          placeholder="Enter permission (e.g., ADMIN)"
        />
        <Button type="submit" className="mt-4 w-full bg-[#00E0B5]">
          Update Permission
        </Button>
      </form>
    </div>
  );
}
