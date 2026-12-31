---
sidebar_position: 3
---

# Deployment

The connector is one container with a PostgreSQL database. Prepare the database and one Secret, then deploy with Helm or with the Kubernetes Operator.

## Before you begin

You need:

- the platform in version 2.21.0 or later
- a namespace in Kubernetes; the examples use `ilm`
- a PostgreSQL server, version 14 or later, that the cluster can reach
- a network plugin in the cluster that enforces NetworkPolicies: the connector does not authenticate its callers
- network access from the cluster to port 5986 (HTTPS) or 5985 (HTTP) of the [prepared Windows server](../windows-server.md)

The image and the chart are public, so you need no registry account.

## 1. Prepare the database

Create a user and a database, or use an existing one. The user must be allowed to create a schema:

```sql
CREATE USER pyadcs WITH PASSWORD '<DB_PASSWORD>';
CREATE DATABASE pyadcs OWNER pyadcs;
```

On its first start, the connector creates the schema `pyadcs` and its tables.

The database holds the passwords of the service accounts in readable form. Restrict access to the database and to its backups.

## 2. Create the Secret

The Secret holds the address and the credentials of the database:

```bash
kubectl -n ilm create secret generic pyadcs-connector-credentials \
  --from-literal=database_host=postgres.example.com \
  --from-literal=database_port=5432 \
  --from-literal=database_name=pyadcs \
  --from-literal=database_user=pyadcs \
  --from-literal=database_password='<DB_PASSWORD>'
```

## 3. Deploy the connector

| | [Helm](helm.md) | [Kubernetes Operator](operator.md) |
|---|---|---|
| You write | A values file | A `Connector` resource |
| Registration in the platform | By hand, or automatic if you set it | By hand |
| Network access | You switch on a NetworkPolicy in the values | The operator creates a NetworkPolicy |
| Requires | Helm 3.8 or later | Kubernetes Operator 1.1.0 or later |

### As part of the platform chart

If you installed the platform with its Helm chart, you can deploy the connector with it. It is then registered and upgraded together with the platform. The platform chart decides the version of the connector: platform chart 2.21.0 installs version 1.2.1, and these pages describe version 1.3.0.

To deploy it:

1. [Create the Secret](#2-create-the-secret) as above. To use the database of the platform, enter its address, name, user and password.
2. Add this to the values of the platform, with the name of your platform release:

   ```yaml
   pyAdcsConnector:
     enabled: true
     existingSecret: pyadcs-connector-credentials
     networkPolicy:
       enabled: true
       ingress:
         - podSelector:
             matchLabels:
               app.kubernetes.io/name: platform-core
         - podSelector:
             matchLabels:
               batch.kubernetes.io/job-name: <PLATFORM_RELEASE>-register-connectors-job
         - podSelector:
             matchLabels:
               app.kubernetes.io/component: test-connection
   ```

   The policy [restricts the network access](helm.md#2-restrict-network-access) to ILM Core, to the job that registers the connectors, and to the pod that `helm test` starts. It needs version 1.3.0 of the connector. Platform chart 2.21.0 installs an older version that ignores `networkPolicy`: with it, first create a NetworkPolicy of your own that admits the same pods to port 8080.

   Other values of the connector, such as `trusted.certificates`, also belong under `pyAdcsConnector`. If the platform has a value in `global.trusted.certificates`, the connector uses only that one. Then add the CA of the Windows server there.

3. Upgrade the platform.
4. In the platform, open **Connectors** and approve `PyADCS-Connector`.

Continue with the [integration guide](../integration-guide.md).

## Sizing

<!-- ilm:sizing -->

Neither method sets resource requests by default. If your cluster needs them, request 100m CPU and 400M memory: with Helm in `image.resources`, with the Kubernetes Operator in `spec.resources`. The memory depends on the number of worker processes, which follows the size of the node. [Set this number](../operations.md#processes-and-memory).
