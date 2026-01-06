# Java Integration Guide

This document describes how to integrate Java clients with the fraud model serving gRPC service.

## Proto Contract

The service uses the protobuf contract defined in `src/fraud_model_serving/grpc/proto/model.proto`.

### Service Definition

```protobuf
package fraud.model.v1;

service ModelServing {
  rpc Predict(PredictRequest) returns (PredictResponse);
  rpc BatchPredict(BatchPredictRequest) returns (BatchPredictResponse);
}
```

### Message Types

Key message types:

- `PredictRequest`: Input for single prediction
- `PredictResponse`: Output with fraud score, decision, and optional explanation
- `BatchPredictRequest`: Batch of multiple PredictRequest messages
- `BatchPredictResponse`: Batch of PredictResponse messages

## Integration Steps

### 1. Copy Proto File

Copy `src/fraud_model_serving/grpc/proto/model.proto` to your Java project:

```
your-java-project/
├── src/
│   └── main/
│       └── proto/
│           └── fraud/
│               └── model/
│                   └── v1/
│                       └── model.proto
```

### 2. Generate Java Stubs

Using Maven with `os-maven-plugin` and `protobuf-maven-plugin`:

```xml
<build>
  <extensions>
    <extension>
      <groupId>kr.motd.maven</groupId>
      <artifactId>os-maven-plugin</artifactId>
      <version>1.7.1</version>
    </extension>
  </extensions>

  <plugins>
    <plugin>
      <groupId>org.xolstice.maven.plugins</groupId>
      <artifactId>protobuf-maven-plugin</artifactId>
      <version>0.6.1</version>
      <configuration>
        <protocArtifact>com.google.protobuf:protoc:3.21.12:exe:${os.detected.classifier}</protocArtifact>
        <pluginId>grpc-java</pluginId>
        <pluginArtifact>io.grpc:protoc-gen-grpc-java:1.59.0:exe:${os.detected.classifier}</pluginArtifact>
        <protoSourceRoot>${project.basedir}/src/main/proto</protoSourceRoot>
      </configuration>
      <executions>
        <execution>
          <goals>
            <goal>compile</goal>
            <goal>compile-custom</goal>
          </goals>
        </execution>
      </executions>
    </plugin>
  </plugins>
</build>
```

Using Gradle:

```gradle
plugins {
    id "com.google.protobuf" version "0.9.4"
}

protobuf {
    protoc {
        artifact = "com.google.protobuf:protoc:3.21.12"
    }
    plugins {
        grpc {
            artifact = "io.grpc:protoc-gen-grpc-java:1.59.0"
        }
    }
    generateProtoTasks {
        all()*.plugins {
            grpc {}
        }
    }
}

dependencies {
    implementation 'io.grpc:grpc-netty-shaded:1.59.0'
    implementation 'io.grpc:grpc-protobuf:1.59.0'
    implementation 'io.grpc:grpc-stub:1.59.0'
    implementation 'javax.annotation:javax.annotation-api:1.3.2'
}
```

### 3. Connect to Service

```java
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;
import fraud.model.v1.ModelServingGrpc;
import fraud.model.v1.ModelServingOuterClass.*;

public class FraudModelClient {
    private final ManagedChannel channel;
    private final ModelServingGrpc.ModelServingBlockingStub blockingStub;

    public FraudModelClient(String host, int port) {
        this.channel = ManagedChannelBuilder
            .forAddress(host, port)
            .usePlaintext()
            .build();

        this.blockingStub = ModelServingGrpc.newBlockingStub(channel);
    }

    public void shutdown() throws InterruptedException {
        channel.shutdown().awaitTermination(5, TimeUnit.SECONDS);
    }
}
```

### 4. Make Predictions

```java
public PredictResponse predict(String requestId, String subjectId) {
    // Build request
    PredictRequest request = PredictRequest.newBuilder()
        .setRequestId(requestId)
        .setEventTimeMs(System.currentTimeMillis())
        .setModelVersion("v1")
        .setFeatureVersion("v1")
        .setSubject(PredictRequest.Subject.newBuilder()
            .setSubjectType("USER")
            .setSubjectId(subjectId)
            .build())
        .setSubgraph(Subgraph.newBuilder()
            .addNodes(Node.newBuilder()
                .setNodeId(subjectId)
                .setNodeType("USER")
                .build())
            .addNodes(Node.newBuilder()
                .setNodeId("device_123")
                .setNodeType("DEVICE")
                .build())
            .addEdges(Edge.newBuilder()
                .setSrc(subjectId)
                .setDst("device_123")
                .setEdgeType("USED")
                .setEventTimeMs(System.currentTimeMillis())
                .setWeight(1.0f)
                .build())
            .setHop(2)
            .setNeighborLimit(100)
            .setSnapshotTimeMs(System.currentTimeMillis())
            .build())
        .addFeatures(Feature.newBuilder()
            .setName("transaction_amount")
            .setValue("150.0")
            .setDtype("float")
            .build())
        .addFeatures(Feature.newBuilder()
            .setName("account_age_days")
            .setValue("30")
            .setDtype("int")
            .build())
        .setNeedExplain(true)
        .setTimeoutMs(5000)
        .build();

    // Call prediction
    return blockingStub.predict(request);
}

public void printResponse(PredictResponse response) {
    System.out.println("Request ID: " + response.getRequestId());
    System.out.println("Fraud Score: " + response.getScore());
    System.out.println("Decision: " + response.getDecision());
    System.out.println("Threshold: " + response.getThreshold());

    if (response.hasExplain()) {
        System.out.println("\nTop Features:");
        for (TopFeature feature : response.getExplain().getTopFeaturesList()) {
            System.out.println("  - " + feature.getName() +
                ": " + feature.getValue() +
                " (contribution: " + feature.getContribution() + ")");
        }

        System.out.println("\nSuspicious Neighbors:");
        for (SuspiciousNeighbor neighbor : response.getExplain().getSuspiciousNeighborsList()) {
            System.out.println("  - " + neighbor.getNodeId() +
                " (" + neighbor.getEdgeType() + "): " + neighbor.getWeight());
        }
    }
}
```

### 5. Batch Prediction

```java
public BatchPredictResponse batchPredict(List<PredictRequest> requests) {
    BatchPredictRequest batchRequest = BatchPredictRequest.newBuilder()
        .addAllRequests(requests)
        .build();

    return blockingStub.batchPredict(batchRequest);
}
```

## Configuration

### Service Connection

Default connection settings:
- **Host**: `localhost` (or configure to your deployment host)
- **Port**: `50051`
- **Protocol**: gRPC over plaintext (use `usePlaintext()` for development)

For production with TLS:
```java
this.channel = ManagedChannelBuilder
    .forAddress(host, port)
    .useTransportSecurity()
    .build();
```

### Model Versions

- **Default**: `v1`
- **Custom**: Specify in `model_version` field of request

### Feature Data Types

Supported `dtype` values:
- `float`: Floating point numbers (e.g., "150.0")
- `int`: Integer values (e.g., "30")
- `bool`: Boolean values ("true" or "false")
- `string`: String values (will be hashed)

### Decision Types

Response `decision` enum values:
- `ALLOW` (0): Transaction allowed
- `REVIEW` (1): Requires manual review
- `REJECT` (2): Transaction rejected

## Error Handling

```java
try {
    PredictResponse response = predict("req-123", "user-456");
    // Process response
} catch (StatusRuntimeException e) {
    Status status = e.getStatus();
    switch (status.getCode()) {
        case INVALID_ARGUMENT:
            // Validation error
            System.err.println("Invalid request: " + status.getDescription());
            break;
        case DEADLINE_EXCEEDED:
            // Timeout
            System.err.println("Request timeout");
            break;
        case INTERNAL:
            // Server error
            System.err.println("Internal server error");
            break;
        default:
            System.err.println("RPC failed: " + status);
    }
}
```

## Best Practices

1. **Reuse Channels**: Create channel once and reuse for multiple calls
2. **Set Timeouts**: Configure appropriate timeouts for production
3. **Batch Requests**: Use `BatchPredict` for multiple predictions to reduce overhead
4. **Handle Explanations**: Only request explanations when needed (`need_explain=false` for faster predictions)
5. **Monitor Metrics**: Use Prometheus metrics endpoint for monitoring

## Service Deployment

### Docker

```bash
docker run -d \
  --name fraud-model-serving \
  -p 50051:50051 \
  -v /path/to/models:/app/models:ro \
  fraud-model-serving:latest
```

### Docker Compose

```yaml
services:
  fraud-model-serving:
    image: fraud-model-serving:latest
    ports:
      - "50051:50051"
    volumes:
      - ./models:/app/models:ro
```

## Troubleshooting

### Connection Issues

- Verify service is running: `curl http://localhost:8000/health`
- Check firewall rules for port 50051
- Verify correct host/port in Java client

### Validation Errors

- Ensure all required fields are populated
- Check that `subject_id` exists in `subgraph.nodes`
- Verify feature values match declared `dtype`

### Performance Issues

- Reduce subgraph size (fewer nodes/edges)
- Set `need_explain=false` if explanations not needed
- Use batch predictions for multiple requests
- Check metrics endpoint: `http://localhost:8000/metrics`

## Support

For issues or questions:
- Check logs from the Python service
- Verify proto version matches between Java and Python
- Test with Python example client first
