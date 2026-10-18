{{/* Stable resource name stem. */}}
{{- define "flask-devops-app.name" -}}
{{- .Values.appName -}}
{{- end -}}

{{/* Minimal stable selector labels. */}}
{{- define "flask-devops-app.selectorLabels" -}}
app: {{ include "flask-devops-app.name" . }}
{{- end -}}

{{/* Object metadata labels; do not use these for pod selectors. */}}
{{- define "flask-devops-app.labels" -}}
{{ include "flask-devops-app.selectorLabels" . }}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" }}
{{- end -}}
