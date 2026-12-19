const path = require("path");
module.exports = {
    uiHost: "127.0.0.1",
    uiPort: 1880,
    flowFile: path.resolve(__dirname, "../nodered/flows.json"),
    flowFilePretty: true,
    editorTheme: {projects: {enabled: false}},
    functionGlobalContext: {}
};
