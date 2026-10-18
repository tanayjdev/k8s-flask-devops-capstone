{{/* Return the configured Flask application name. */}}
{{- define "flask-devops-app.name" -}}
{{- .Values.appName | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Stable Flask selector labels. Do not add release-specific labels here. */}}
{{- define "flask-devops-app.selectorLabels" -}}
app: flask-app
{{- end -}}

{{/* Common metadata labels for chart-managed resources. */}}
{{- define "flask-devops-app.labels" -}}
{{ include "flask-devops-app.selectorLabels" . }}
app.kubernetes.io/name: {{ include "flask-devops-app.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" }}
{{- end -}}
