declare module "~icons/*?raw*" {
  const svg: string;
  export default svg;
}

declare module "~icons/*?raw" {
  const svg: string;
  export default svg;
}

declare module "~icons/*?raw&width=1em&height=1em" {
  const svg: string;
  export default svg;
}

declare module "~icons/*" {
  import type { Component } from "vue";

  const component: Component;
  export default component;
}
