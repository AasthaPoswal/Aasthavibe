import React, { useEffect, useState } from "react";
import * as XLSX from "xlsx";
import { saveAs } from "file-saver";

const MatchResults = () => {
  const [matchResults, setMatchResults] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("http://localhost/roommate-matching_/admin-dashboard/flask_backend/fetch_match_results.php")
      .then((res) => res.text()) // First get raw text for debugging
      .then((text) => {
        console.log("Raw match data response:", text); // For debugging
        const data = JSON.parse(text); // Convert to JSON
        if (!Array.isArray(data)) {
          throw new Error("Invalid match data format");
        }
        setMatchResults(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error("Error fetching match results:", err);
        setError("Failed to load match results.");
        setLoading(false);
      });
  }, []);

  const filteredResults = matchResults.filter((item) =>
  (item.user_name?.toLowerCase().includes(searchTerm.toLowerCase()) || 
   item.matched_with_name?.toLowerCase().includes(searchTerm.toLowerCase()))
);


  const exportToExcel = () => {
    const worksheet = XLSX.utils.json_to_sheet(matchResults);
    const workbook = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(workbook, worksheet, "MatchResults");
    const buffer = XLSX.write(workbook, { bookType: "xlsx", type: "array" });
    saveAs(new Blob([buffer], { type: "application/octet-stream" }), "match_results.xlsx");
  };

  return (
    <div className="p-4">
      <h2 className="text-xl font-semibold mb-4">Match Results</h2>

      <div className="flex flex-wrap gap-4 mb-4">
        <input
          type="text"
          placeholder="Search by student or partner name..."
          className="border px-3 py-2 rounded w-full max-w-sm"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
        />
        <button
          onClick={exportToExcel}
          className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded"
        >
          Export to Excel
        </button>
      </div>

      {error && <p className="text-red-600 mb-4">{error}</p>}

      {loading ? (
        <p>Loading match results...</p>
      ) : filteredResults.length === 0 ? (
        <p className="text-gray-500">No match found.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border border-gray-300">
            <thead className="bg-gray-100">
              <tr>
                <th className="border px-4 py-2 text-left">User</th>
                <th className="border px-4 py-2 text-left">Matched With</th>
                <th className="border px-4 py-2 text-left">Score</th>
                <th className="border px-4 py-2 text-left">Room</th>
                <th className="border px-4 py-2 text-left">Created At</th>
              </tr>
            </thead>
            <tbody>
              {filteredResults.map((item, idx) => (
                <tr key={idx} className="hover:bg-gray-50">
                  <td className="border px-4 py-2">{item.user_name}</td>
                  <td className="border px-4 py-2">{item.matched_with_name}</td>
                  <td className="border px-4 py-2">{item.score}</td>
                  <td className="border px-4 py-2">{item.room_number}</td>
                  <td className="border px-4 py-2">{item.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default MatchResults;
