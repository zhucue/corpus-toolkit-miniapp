import { defineConfig } from "vite";
import uniPlugin from "@dcloudio/vite-plugin-uni";
import Icons from "unplugin-icons/vite";

const uni = typeof uniPlugin === "function" ? uniPlugin : uniPlugin.default;

export default defineConfig({
  plugins: [uni(), Icons({ compiler: "vue3", autoInstall: false })],
});
