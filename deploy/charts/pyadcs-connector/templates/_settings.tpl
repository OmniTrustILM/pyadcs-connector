{{/*
What is fixed for this connector and not a choice of the user. The README of chart-lib describes the settings:
https://github.com/OmniTrustILM/helm-common#settings
*/}}
{{- define "pyadcs-connector.settings" -}}
{{- /* the default is the chart name, which is an alias with capital letters in the platform chart */}}
containerName: pyadcs-connector
names:
  deployment: pyadcs-connector-deployment
  service: pyadcs-connector-service
  secret: pyadcs-connector-secret
probePaths:
  liveness: /v1
  readiness: /v1
  startup: /v1
testPath: /v1
env:
  - name: LOG_LEVEL
    value: {{ .Values.logging.level | quote }}
  {{- /* a user can mount the file with additionalVolumeMounts instead of setting trusted.certificates */}}
  {{- $mounts := include "chart-lib.customizations.render.yaml" (dict "parts" (list .Values.global.additionalVolumeMounts .Values.additionalVolumeMounts) "context" $) }}
  {{- if contains "/etc/ssl/certs/pyadcs-trusted-cas.crt" $mounts }}
  - name: REQUESTS_CA_BUNDLE
    value: /etc/ssl/certs/pyadcs-trusted-cas.crt
  {{- end }}
{{- /* values.yaml has the keys of the older charts, so a key that is missing was set to null by the user */}}
legacyValues: true
proxy: true
database:
  env: fields
trustedCertificates:
  fixedNames: true
  mountPath: /etc/ssl/certs/pyadcs-trusted-cas.crt
  mountPathEnv: REQUESTS_CA_BUNDLE
{{- end -}}
