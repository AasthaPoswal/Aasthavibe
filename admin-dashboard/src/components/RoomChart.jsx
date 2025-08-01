import React from "react";
import { PieChart, Pie, Cell, Tooltip, Legend } from "recharts";

const COLORS = ["#4ade80", "#60a5fa", "#facc15"];

const RoomChart = ({ data }) => {
  return (
    <div className="bg-white mt-6 p-4 rounded-xl shadow">
      <h2 className="text-lg font-semibold mb-2">Room Type Distribution</h2>
      <PieChart width={300} height={250}>
        <Pie
          data={data}
          dataKey="count"
          nameKey="type"
          cx="50%"
          cy="50%"
          outerRadius={80}
          label
        >
          {data.map((_, index) => (
            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip />
        <Legend />
      </PieChart>
    </div>
  );
};

export default RoomChart;
