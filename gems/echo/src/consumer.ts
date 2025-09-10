import { Kafka } from "kafkajs";
import dotenv from "dotenv";

dotenv.config();

const brokers = (process.env.KAFKA_BROKERS || "localhost:9092").split(",");
const kafka = new Kafka({ brokers });

const consumer = kafka.consumer({ groupId: "gem-echo-group" });
const producer = kafka.producer();

async function start() {
  await consumer.connect();
  await producer.connect();

  await consumer.subscribe({ topic: "gem.command.echo", fromBeginning: true });

  await consumer.run({
    eachMessage: async ({ topic, partition, message }) => {
      const key = message.key?.toString();
      const value = message.value?.toString();
      console.log("Received", { topic, partition, key, value });

      // Echo behavior: publish to gem.result.echo
      const result = { key, result: value };
      await producer.send({
        topic: "gem.result.echo",
        messages: [{ key: key || "", value: JSON.stringify(result) }],
      });
      console.log("Published gem.result.echo", result);
    },
  });
}

start().catch((e) => {
  console.error(e);
  process.exit(1);
});
