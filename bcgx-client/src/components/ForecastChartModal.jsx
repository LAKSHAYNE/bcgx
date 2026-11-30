
import React from 'react';
import Modal from '@mui/material/Modal';
import Box from '@mui/material/Box';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Title,
  Tooltip,
  Legend
} from 'chart.js';

ChartJS.register(LineElement, PointElement, CategoryScale, LinearScale, Title, Tooltip, Legend);

const style = {
  position: 'absolute',
  top: '50%',
  left: '50%',
  transform: 'translate(-50%, -50%)',
  width: 520,
  bgcolor: 'background.paper',
  boxShadow: 24,
  p: 4,
  borderRadius: 3
};

const ForecastChartModal = ({ open, handleClose, productData }) => {
  // Prepare chart labels and data
  const labels = productData.map((item, idx) => `Month ${idx + 1}`);
  const actualData = productData.map(item => Number(item.units_sold));
  const forecastData = productData.map(item => Number(item.demand_forecast));

  const data = {
    labels,
    datasets: [
      {
        label: 'Forcast',
        data: forecastData,
        borderColor: 'rgba(54, 162, 235, 1)',
        backgroundColor: 'rgba(54, 162, 235, 0.2)',
        fill: false,
        tension: 0.4
      },
    ]
  };

  const options = {
    responsive: true,
    plugins: {
      title: {
        display: true,
        text: 'Actual vs. Forecast Chart'
      },
      legend: {
        position: 'top'
      }
    },
    scales: {
      y: { beginAtZero: true }
    }
  };
  console.log("Forecast Data:", productData);
  return (
    <Modal open={open} onClose={handleClose}>
      <Box sx={style}>
        <Line data={data} options={options} />
      </Box>
    </Modal>
  );
};

export default ForecastChartModal;
