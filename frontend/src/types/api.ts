export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T | null;
  timestamp: number;
}

export type Language = "zh" | "en";
export type AnalysisMetric = "ttr" | "sttr" | "mtld" | "mattr";

export interface ResourceRef {
  id: string;
  version?: string;
}

export interface AnalysisConfig {
  language: Language;
  profile?: ResourceRef;
  resources: {
    tokenizer?: ResourceRef;
    stopwords?: ResourceRef;
    lemmatizer?: ResourceRef;
    referenceFrequency?: ResourceRef;
    sentenceBank?: ResourceRef;
    cleaningRules?: ResourceRef;
    ratingStandard?: ResourceRef;
  };
  options: Record<string, string | number | boolean>;
}

export interface MetaResource {
  category: string;
  id: string;
  name: string;
  version: string;
  authority: string;
}

export interface AnalysisResultMeta {
  profile: { id: string; version: string; name: string };
  resources: MetaResource[];
  method: {
    summary: string;
    tokenization: string;
    normalization: string;
    filtering: string;
    calculation: string;
  };
  warnings: Array<{ code: string; message: string }>;
}

export interface LoginData {
  token: string;
  expiresIn: number;
  isNewUser: boolean;
}

export interface UserInfo {
  userId: number;
  openid: string;
  nickname: string;
  avatarUrl: string;
  tier: string;
  tierExpiry: string | null;
  quota: {
    analysisUsed: number;
    analysisLimit: number | null;
    queryUsed: number;
    queryLimit: number | null;
  };
}

export interface ProfileItem {
  id: string;
  name: string;
  language: Language;
  domain: string;
  description: string;
  isDefault: boolean;
  version: string;
  resourcesConfig: Record<string, string>;
  status: string;
}

export interface ResourceItem {
  id: string;
  name: string;
  category: string;
  language: string;
  domain: string;
  version: string;
  authority: string;
  citation: string;
  description: string;
  license: string;
  status: string;
  entryCount: number;
}

export interface WordFrequencyData {
  summary: { totalTokens: number; totalTypes: number };
  items: Array<{ token: string; count: number; frequency: number }>;
  meta: AnalysisResultMeta;
}

export interface NgramData {
  n: number;
  totalNgrams: number;
  items: Array<{ ngram: string; count: number; frequency: number }>;
  meta: AnalysisResultMeta;
}

export interface LexicalDiversityData {
  summary: { totalTokens: number; totalTypes: number };
  metrics: Record<AnalysisMetric, number | null>;
  compareMetrics: Record<AnalysisMetric, number | null> | null;
  interpretation: { notes: Array<{ metric: string; rating: string | null; message: string }> };
  meta: AnalysisResultMeta;
}

export interface LogLikelihoodItem {
  word: string;
  freqCorpus1: number;
  freqCorpus2: number;
  ll: number;
  significance: string;
  direction: string;
  effectSize: number;
}

export interface CleanData {
  cleanedText: string;
  stats: { removedChars: number; removedLines: number; rulesApplied: string[] };
  meta: AnalysisResultMeta;
}

export interface FileExtractWarning {
  code: string;
  message: string;
}

export interface FileExtractData {
  fileName: string;
  fileType: "txt" | "pdf" | "excel";
  size: number;
  text: string;
  charCount: number;
  warnings: FileExtractWarning[];
}

export interface SentenceItem {
  id: number;
  text: string;
  section: string;
  functions: string[];
  sourceType: string;
  sourceLabel: string;
  usageNote: string;
}

export interface SentenceListData {
  items: SentenceItem[];
  total: number;
  page: number;
  pageSize: number;
  recommendations: SentenceItem[];
  meta: AnalysisResultMeta;
}
