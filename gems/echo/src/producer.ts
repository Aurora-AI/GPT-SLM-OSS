import { Kafka } from "kafkajs";
import dotenv from "dotenv";

dotenv.config();

const brokers = (process.env.KAFKA_BROKERS || "localhost:9092").split(",");
const kafka = new Kafka({ brokers });

const producer = kafka.producer();

async function run() {
  await producer.connect();
  const message = {
    taskId: "task-echo-1",
    payload: { text: "hello echo" },
  };

  await producer.send({
    topic: "gem.command.echo",
    messages: [{ key: message.taskId, value: JSON.stringify(message) }],
  });

  console.log("Published gem.command.echo", message);
  await producer.disconnect();
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
