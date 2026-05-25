declare namespace WechatFilePicker {
  interface ChooseMessageFile {
    name: string;
    path: string;
    size: number;
  }

  interface ChooseMessageFileResult {
    tempFiles: ChooseMessageFile[];
    errMsg: string;
  }

  interface ChooseMessageFileOptions {
    count: number;
    type: "file";
    extension: string[];
    success(result: ChooseMessageFileResult): void;
    fail(): void;
  }
}

declare const wx: {
  chooseMessageFile(options: WechatFilePicker.ChooseMessageFileOptions): void;
  getFileSystemManager(): {
    writeFile(options: {
      filePath: string;
      data: string;
      encoding: "utf8";
      success(): void;
      fail(error: { errMsg: string }): void;
    }): void;
  };
  openDocument(options: {
    filePath: string;
    fileType?: "doc" | "docx" | "xls" | "xlsx" | "ppt" | "pptx" | "pdf";
    showMenu?: boolean;
    success(): void;
    fail(error: { errMsg: string }): void;
  }): void;
  shareFileMessage(options: {
    filePath: string;
    fileName?: string;
    success(): void;
    fail(error: { errMsg: string }): void;
  }): void;
  env: {
    USER_DATA_PATH: string;
  };
};
