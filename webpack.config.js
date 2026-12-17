// Builds siftflo's bundle, siftflo/siftflo.min.js, which the wheel ships and
// Dash serves to apps that import siftflo. React and ReactDOM are Dash's
// (externals); React Flow, zustand, and React 19's JSX runtime are bundled.
const path = require("path");

module.exports = (_env, argv) => ({
  entry: "./src/index.js",
  output: {
    path: path.resolve(__dirname, "siftflo"),
    filename: "siftflo.min.js",
    // Dash finds each component as window.siftflo.<Name>.
    library: { name: "siftflo", type: "window" },
  },
  externals: {
    react: "React",
    "react-dom": "ReactDOM",
  },
  devtool: argv.mode === "development" ? "eval-source-map" : "source-map",
  module: {
    rules: [
      {
        test: /\.jsx?$/,
        exclude: /node_modules/,
        use: {
          loader: "babel-loader",
          options: {
            presets: [
              ["@babel/preset-env", { targets: "defaults" }],
              ["@babel/preset-react", { runtime: "automatic" }],
            ],
          },
        },
      },
      {
        // Injected into the page when the bundle loads: Dash serves scripts.
        test: /\.css$/,
        use: ["style-loader", "css-loader"],
      },
    ],
  },
  performance: {
    // React Flow is most of the bundle; webpack's 244 KB hint is for pages.
    maxAssetSize: 600 * 1024,
    maxEntrypointSize: 600 * 1024,
  },
});
