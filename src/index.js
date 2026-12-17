// siftflo's bundle: Dash finds each component as window.siftflo.<Name>.
// React Flow's styles first, then siftflo's, which win (see siftflo.css).
import "@xyflow/react/dist/style.css";
import "./flow/siftflo.css";
import Flow from "./components/Flow.react";

export { Flow };
