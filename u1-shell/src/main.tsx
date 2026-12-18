import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import ResearchDeskUI from "./v2/ResearchDeskUI";
import "./styles/app.css";
import "./styles/v2.css";

const container = document.getElementById("root");
if (!container) throw new Error("root element missing");

createRoot(container).render(
  <StrictMode>
    <ResearchDeskUI />
  </StrictMode>,
);
