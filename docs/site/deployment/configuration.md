---
sidebar_position: 3
---

# Configuration reference

The connector reads its settings from environment variables when it starts.

| Method | Where to set a variable |
|---|---|
| Helm | The chart value in the table |
| Kubernetes Operator | `spec.env` of the `Connector` resource, or `spec.secretRefs` for a value from the Secret |

<!-- ilm:parameters -->

| Variable | Default | Helm chart value | Description |
|---|---|---|---|
| `DATABASE_HOST` | `localhost` | `existingSecret`, key `database_host` | Host of the PostgreSQL server |
| `DATABASE_PORT` | `5432` | `existingSecret`, key `database_port` | Port of the PostgreSQL server |
| `DATABASE_NAME` | none, required | `existingSecret`, key `database_name` | Name of the database |
| `DATABASE_USER` | none, required | `existingSecret`, key `database_user` | User of the database |
| `DATABASE_PASSWORD` | none, required | `existingSecret`, key `database_password` | Password of the database user |
| `DATABASE_SCHEMA` | `pyadcs` | `database.schema` | Schema of the connector in the database |
| `LOG_LEVEL` | `INFO` | `logging.level` | Level of the log: `DEBUG`, `INFO`, `WARN` or `ERROR`. Write it in capital letters: the connector does not start with an unknown value such as `info`. `DEBUG` can write sensitive data to the log |
| `GUNICORN_WORKERS` | number of CPUs of the node | `additionalEnv.variables` | Number of worker processes, see [Processes and memory](../operations.md#processes-and-memory) |
| `GUNICORN_THREADS` | `4` | `additionalEnv.variables` | Requests that one worker answers at the same time |
| `REQUESTS_CA_BUNDLE` | empty | set from `trusted` | File with the CA certificates that the connector trusts |
| `HTTP_PROXY` | empty | `httpProxy` | Proxy for HTTP connections |
| `HTTPS_PROXY` | empty | `httpsProxy` | Proxy for HTTPS connections |
| `NO_PROXY` | empty | `noProxy` | Hosts that the connector reaches without the proxy |
| `ADCS_SEARCH_PAGE_SIZE` | `1000` | `additionalEnv.variables` | Certificates that a discovery reads from the CA in one step |
| `ADCS_ISSUE_POLLING_INTERVAL` | `100` | `additionalEnv.variables` | Time in milliseconds before the connector checks again whether the CA issued the certificate |
| `ADCS_ISSUE_POLLING_TIMEOUT` | `3000` | `additionalEnv.variables` | Time in milliseconds to wait for the certificate. |
| `CERTIFICATE_CLEANUP_ENABLED` | `true` | `additionalEnv.variables` | Turns the [clean-up of the database](../operations.md#clean-up-of-the-database) on or off |
| `CERTIFICATE_CLEANUP_INTERVAL_SECONDS` | `86400` | `additionalEnv.variables` | Time in seconds between two clean-ups |
| `CERTIFICATE_CLEANUP_BATCH_SIZE` | `1000` | `additionalEnv.variables` | Certificates that the clean-up deletes in one transaction |

<!-- /ilm:parameters -->

The connector always listens on port 8080. Keep the chart value `service.port`.

## Set a variable that has no chart value

Add it to `additionalEnv.variables`:

```yaml
additionalEnv:
  variables:
    - name: GUNICORN_WORKERS
      value: "2"
```

With the Kubernetes Operator, add it to `spec.env`.

## Trust the certificate of the Windows server

With HTTPS, the connector checks the certificate of the Windows server. Give it the certificate of the CA that issued it, in PEM format. For several servers, put all CA certificates one after another.

With Helm, set the chart value `trusted.certificates`, as shown in the [Helm guide](helm.md#1-write-the-values).

If the certificates are already in a Secret of your own in the namespace, name the Secret instead. It cannot be the Secret `trusted-certificates-pyadcs-connector`, which belongs to the chart. After you change your Secret, restart the pod yourself:

```yaml
trusted:
  existingSecret:
    name: windows-server-ca
    key: ca.crt
```

With the Kubernetes Operator, save the certificates as `ca.crt` and create a ConfigMap:

```bash
kubectl -n ilm create configmap pyadcs-connector-trusted-cas --from-file=ca.crt
```

Then add this to `spec` of the `Connector` resource. If `env` exists, add the variable to it:

```yaml
env:
  - name: REQUESTS_CA_BUNDLE
    value: /etc/pyadcs/ca.crt
configMapRefs:
  - name: pyadcs-connector-trusted-cas
    type: volume
    mountPath: /etc/pyadcs
```

## Use a proxy

If you set a proxy, the connector also uses it for the connections to the Windows servers. To reach them directly, name them in `noProxy`:

```yaml
httpsProxy: http://proxy.example.com:3128
noProxy: .example.com
```

In the platform chart, `global.httpProxy`, `global.httpsProxy` and `global.noProxy` take precedence. Add the Windows servers to `global.noProxy` if it is set.

## Credentials in the chart values

Without `existingSecret`, the chart creates the Secret `pyadcs-connector-secret` from the `database` values, and connects through the PgBouncer of the platform at `pg-bouncer-service:5432`. Set `global.database.pgBouncer.enabled` to `false` to connect to `database.host` directly. A value in `global.database` takes precedence over the one in `database`. Helm keeps these values in its release history, so prefer your own Secret. Your Secret must have another name than this one. When you change these values and upgrade, the pod restarts.
