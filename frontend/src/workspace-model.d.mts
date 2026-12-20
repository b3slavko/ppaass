
export const VIEWS: readonly ["conversation", "process", "findings", "evidence"];
export function currentCheckpoint(workflow: any): any;
export function classifyApiError(error: any): string;
export function processFacts(workflow: any): any[];
export function evidenceReferences(workflow: any): any[];
