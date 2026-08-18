import axios from "axios";

const API = axios.create({
    baseURL: ""
});

export const predictAttack = (data) =>
    API.post("/ai/predict", { data });

export const getIntrusionReport = () =>
    API.get("/api/intrusion-report");
