import type { paths } from "./schema";

type ProjectContext =
  paths["/api/v1/projects/{project_id}/context"]["get"]["responses"][200]["content"]["application/json"];

export interface LocalAnalystContext {
  analystId: string;
  projectId: string;
}

export async function getProjectContext(
  projectId: string,
  localContext: LocalAnalystContext,
): Promise<ProjectContext> {
  const response = await fetch(
    `/api/v1/projects/${encodeURIComponent(projectId)}/context`,
    {
      headers: {
        "X-Analyst-ID": localContext.analystId,
        "X-Project-ID": localContext.projectId,
      },
    },
  );

  if (!response.ok) {
    throw new Error(`Project context request failed with status ${response.status}`);
  }

  return (await response.json()) as ProjectContext;
}
