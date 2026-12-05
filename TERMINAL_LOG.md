# TERMINAL_LOG — B0

## Before fixes

```
$ kubectl -n haven get pods
NAME                         READY   STATUS    RESTARTS   AGE
photo-api-55fcf8c694-2xm9h   0/1     Running   0          4m35s

$ kubectl -n haven describe pod -l app=photo-api
Name:             photo-api-55fcf8c694-2xm9h
Namespace:        haven
Priority:         0
Service Account:  photo-api
Node:             haven-control-plane/172.18.0.2
Start Time:       Sat, 05 Dec 2026 14:36:10 +0530
Labels:           app=photo-api
                  pod-template-hash=55fcf8c694
Annotations:      <none>
Status:           Running
IP:               10.244.0.5
IPs:
  IP:           10.244.0.5
Controlled By:  ReplicaSet/photo-api-55fcf8c694
Containers:
  photo-api:
    Container ID:   containerd://b3bb5db9252648aeb8753f0ba5188c9d2295b1fad31ea19ac45d4948f6005493
    Image:          haven/photo-api:dev
    Image ID:       docker.io/library/import-2026-12-05@sha256:00c40e69abca7fb1d719e68f0e78ad9e0a86328b0f29a77cd154c4064baa9420
    Port:           8080/TCP
    Host Port:      0/TCP
    State:          Running
      Started:      Sat, 05 Dec 2026 14:36:11 +0530
    Ready:          False
    Restart Count:  0
    Liveness:       http-get http://:8080/healthz delay=5s timeout=1s period=5s #success=1 #failure=3
    Readiness:      http-get http://:8080/ready delay=0s timeout=1s period=5s #success=1 #failure=3
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-vvzmc (ro)
Conditions:
  Type                        Status
  PodReadyToStartContainers   True 
  Initialized                 True 
  Ready                       False 
  ContainersReady             False 
  PodScheduled                True 
Volumes:
  kube-api-access-vvzmc:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                    From               Message
  ----     ------     ----                   ----               -------
  Normal   Scheduled  4m5s                   default-scheduler  Successfully assigned haven/photo-api-55fcf8c694-2xm9h to haven-control-plane
  Normal   Pulled     4m4s                   kubelet            spec.containers{photo-api}: Container image "haven/photo-api:dev" already present on machine and can be accessed by the pod
  Normal   Created    4m4s                   kubelet            spec.containers{photo-api}: Container created
  Normal   Started    4m4s                   kubelet            spec.containers{photo-api}: Container started
  Warning  Unhealthy  4m4s                   kubelet            spec.containers{photo-api}: Readiness probe failed: Get "http://10.244.0.5:8080/ready": dial tcp 10.244.0.5:8080: connect: connection refused
  Warning  Unhealthy  2m13s (x24 over 4m3s)  kubelet            spec.containers{photo-api}: Readiness probe failed: HTTP probe failed with statuscode: 503
```

Pod logs (one readiness cycle):

```
$ kubectl -n haven logs -l app=photo-api
10.244.0.1 "GET /healthz HTTP/1.1" 200 -
10.244.0.1 "GET /ready HTTP/1.1" 503 -
config load failed: HTTP 403 from the Kubernetes API: {"kind":"Status","apiVersion":"v1","metadata":{},"status":"Failure","message":"configmaps \"haven-config\" is forbidden: User \"system:serviceaccount:haven:photo-api\" cannot get resource \"configmaps\" in API group \"\" in the namespace \"haven\"","reason":"Forbidden","details":{"name":"haven-config","kind":"configmaps"},"code":403}
```

Endpoints once the pod was Ready (after the RBAC fix, before the targetPort fix):

```
$ kubectl -n haven get endpoints photo-api
NAME        ENDPOINTS         AGE
photo-api   10.244.0.5:8081   7m41s
```

## After fixes

Same pod: the RBAC fix took effect without a restart, so the Unhealthy events below are
from before the fix (see their ages). Current state: Ready True.

```
$ kubectl -n haven get pods
NAME                         READY   STATUS    RESTARTS   AGE
photo-api-55fcf8c694-2xm9h   1/1     Running   0          11m

$ kubectl -n haven describe pod -l app=photo-api
Name:             photo-api-55fcf8c694-2xm9h
Namespace:        haven
Priority:         0
Service Account:  photo-api
Node:             haven-control-plane/172.18.0.2
Start Time:       Sat, 05 Dec 2026 14:36:10 +0530
Labels:           app=photo-api
                  pod-template-hash=55fcf8c694
Annotations:      <none>
Status:           Running
IP:               10.244.0.5
IPs:
  IP:           10.244.0.5
Controlled By:  ReplicaSet/photo-api-55fcf8c694
Containers:
  photo-api:
    Container ID:   containerd://b3bb5db9252648aeb8753f0ba5188c9d2295b1fad31ea19ac45d4948f6005493
    Image:          haven/photo-api:dev
    Image ID:       docker.io/library/import-2026-12-05@sha256:00c40e69abca7fb1d719e68f0e78ad9e0a86328b0f29a77cd154c4064baa9420
    Port:           8080/TCP
    Host Port:      0/TCP
    State:          Running
      Started:      Sat, 05 Dec 2026 14:36:11 +0530
    Ready:          True
    Restart Count:  0
    Liveness:       http-get http://:8080/healthz delay=5s timeout=1s period=5s #success=1 #failure=3
    Readiness:      http-get http://:8080/ready delay=0s timeout=1s period=5s #success=1 #failure=3
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-vvzmc (ro)
Conditions:
  Type                        Status
  PodReadyToStartContainers   True 
  Initialized                 True 
  Ready                       True 
  ContainersReady             True 
  PodScheduled                True 
Volumes:
  kube-api-access-vvzmc:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                   From               Message
  ----     ------     ----                  ----               -------
  Normal   Scheduled  11m                   default-scheduler  Successfully assigned haven/photo-api-55fcf8c694-2xm9h to haven-control-plane
  Normal   Pulled     11m                   kubelet            spec.containers{photo-api}: Container image "haven/photo-api:dev" already present on machine and can be accessed by the pod
  Normal   Created    11m                   kubelet            spec.containers{photo-api}: Container created
  Normal   Started    11m                   kubelet            spec.containers{photo-api}: Container started
  Warning  Unhealthy  11m                   kubelet            spec.containers{photo-api}: Readiness probe failed: Get "http://10.244.0.5:8080/ready": dial tcp 10.244.0.5:8080: connect: connection refused
  Warning  Unhealthy  6m45s (x65 over 11m)  kubelet            spec.containers{photo-api}: Readiness probe failed: HTTP probe failed with statuscode: 503
```

Request to the Service:

```
$ kubectl -n haven port-forward svc/photo-api 8080:80
$ curl -sv localhost:8080/
< HTTP/1.0 200 OK
{"service": "photo-api", "config": {"max_upload_mb": "25", "region": "us-east-1"}}

```
