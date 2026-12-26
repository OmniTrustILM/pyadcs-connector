# Deploying pyadcs-connector with the ILM operator

`pyadcs-connector.connector.yaml` is a `Connector` resource for a cluster where the ILM operator runs. From it the operator renders a Deployment, a Service, a ServiceAccount and a NetworkPolicy. Use it instead of the Helm chart in [`deploy/charts/pyadcs-connector`](../charts/pyadcs-connector), not together with it.

## Prerequisites

- The ILM operator 1.1.0 or later and its `Connector` CRD.
- A PostgreSQL database, and a user that may create a schema in it.
- The Secret `pyadcs-connector-credentials` in the namespace of the connector, with the keys `database_host`, `database_port`, `database_name`, `database_user` and `database_password`. [Prepare the deployment](../../docs/site/deployment/index.md#2-create-the-secret) shows how to create it.

## Apply the manifest

1. Replace the placeholders:

   | Placeholder | Value |
   |---|---|
   | `<NAMESPACE>` | Namespace of the connector, for example `ilm` |
   | `<IMAGE_TAG>` | Released version of the connector |

2. If the Windows server uses HTTPS, [add the certificate of its CA](../../docs/site/deployment/configuration.md#trust-the-certificate-of-the-windows-server).
3. If other workloads share the namespace, or the platform runs in another one, [restrict the network access](../../docs/site/deployment/operator.md#network-access) first: the connector does not authenticate its callers.
4. Apply it, and wait until the phase is `Running`:

   ```bash
   kubectl apply -f pyadcs-connector.connector.yaml
   kubectl -n <NAMESPACE> get connector pyadcs-connector
   ```

5. Register the connector in the platform by hand, with the version `v1`. The operator registers v2 connectors only.

[Deploy with the Kubernetes Operator](../../docs/site/deployment/operator.md) describes the registration, the NetworkPolicy, and what remains when the resource is deleted.
