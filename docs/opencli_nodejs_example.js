
const { exec } = require("child_process");
const fs = require("fs");
const path = require("path");

/**
 * 调用 OpenCLI 命令并返回其输出。
 * @param {string} site OpenCLI 站点名称，例如 'twitter'
 * @param {string} command OpenCLI 命令名称，例如 'search'
 * @param {object} args 命令参数，字典形式，例如 { query: 'AI', limit: 5 }
 * @param {string} outputFormat 输出格式，默认为 'json'
 * @returns {Promise<object|null>} OpenCLI 命令的 JSON 输出（如果成功），否则返回 null
 */
async function callOpencli(site, command, args = {}, outputFormat = "json") {
  let cmd = [`opencli`, site, command, `-f`, outputFormat];
  for (const key in args) {
    cmd.push(`--${key}`);
    cmd.push(String(args[key]));
  }
  const fullCommand = cmd.join(" ");
  console.log(`Executing command: ${fullCommand}`);

  return new Promise((resolve) => {
    exec(fullCommand, { encoding: "utf8" }, (error, stdout, stderr) => {
      if (error) {
        console.error(`OpenCLI command failed with error: ${stderr}`);
        return resolve(null);
      }
      try {
        resolve(JSON.parse(stdout));
      } catch (parseError) {
        console.error(`Failed to parse JSON from OpenCLI output: ${stdout}`);
        resolve(null);
      }
    });
  });
}

/**
 * 将数据保存到指定目录的 JSON 文件中。
 * @param {object|Array} data 要保存的数据
 * @param {string} filename 文件名，例如 'twitter_ai_data.json'
 * @param {string} directory 保存目录，默认为 './data'
 * @returns {Promise<string|null>} 保存文件的完整路径，如果失败则返回 null
 */
async function saveDataToFile(data, filename, directory = "./data") {
  const outputDir = path.resolve(directory);
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }
  const filepath = path.join(outputDir, filename);
  try {
    await fs.promises.writeFile(filepath, JSON.stringify(data, null, 4), "utf8");
    console.log(`Data successfully saved to ${filepath}`);
    return filepath;
  } catch (writeError) {
    console.error(`Failed to save data to file ${filepath}: ${writeError}`);
    return null;
  }
}

/**
 * 从 JSON 文件加载数据。
 * @param {string} filepath JSON 文件的路径
 * @returns {Promise<object|Array|null>} 加载的数据，如果失败则返回 null
 */
async function loadDataFromFile(filepath) {
  try {
    const data = await fs.promises.readFile(filepath, "utf8");
    console.log(`Data successfully loaded from ${filepath}`);
    return JSON.parse(data);
  } catch (readError) {
    console.error(`Failed to load data from file ${filepath}: ${readError}`);
    return null;
  }
}

// --- 示例用法 ---
(async () => {
  // 1. 调用 OpenCLI 采集数据
  // 假设 OpenCLI 已安装并配置好，且 'twitter' 适配器可用
  // 实际运行时，请确保 opencli 命令行工具在 PATH 中可访问
  // 并且您已登录 Chrome，以便 OpenCLI 复用登录状态

  // 模拟采集 Twitter 上的 'AI' 搜索结果，限制 5 条
  const twitterData = await callOpencli(
    "twitter",
    "search",
    { query: "AI", limit: 5 }
  );

  if (twitterData) {
    // 2. 将数据保存到指定位置
    const outputDir = "./collected_data_node";
    const savedFilepath = await saveDataToFile(
      twitterData,
      "twitter_ai_search_results.json",
      outputDir
    );

    // 3. 将数据传递到下一个功能模块（例如，加载数据并进行简单处理）
    if (savedFilepath) {
      const loadedData = await loadDataFromFile(savedFilepath);
      console.log("\n--- Loaded Data for Next Module ---");
      // 假设下一个模块需要处理前两条推文的文本
      if (Array.isArray(loadedData) && loadedData.length > 0) {
        loadedData.slice(0, 2).forEach((item, index) => {
          console.log(`Tweet ${index + 1} text: ${item.text || "N/A"}`);
        });
      } else {
        console.log("No data or unexpected data format to process.");
      }
    }
  } else {
    console.log("Failed to collect data from OpenCLI.");
  }
})();
