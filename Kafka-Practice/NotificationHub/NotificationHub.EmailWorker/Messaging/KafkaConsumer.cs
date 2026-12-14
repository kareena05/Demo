using Confluent.Kafka;
using NotificationHub.Application.Constants;
using NotificationHub.Application.Events;
using NotificationHub.Application.Interfaces;
using NotificationHub.Domain.Entities;
using NotificationHub.EmailWorker.Configuration;
using NotificationHub.Infrastructure.Configuration;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace NotificationHub.EmailWorker.Messaging
{
    public class KafkaConsumer : BackgroundService
    {
        private readonly KafkaSettings _settings;
        private readonly IKafkaProducer _kafkaProducer;
        private readonly IIdempotencyService _idempotencyService;
        private readonly Dictionary<string, int> _retryCounts = new();
        public KafkaConsumer(KafkaSettings settings, IKafkaProducer kafkaProducer,IIdempotencyService idempotencyService)
        {
            _settings = settings;
            _kafkaProducer = kafkaProducer;
            _idempotencyService = idempotencyService;
        }

        protected async override Task ExecuteAsync(CancellationToken cancellationToken)
        {
            var config = new ConsumerConfig
            {
                BootstrapServers = _settings.BootstrapServers,

                GroupId = _settings.GroupId,

                AutoOffsetReset = AutoOffsetReset.Earliest,

                EnableAutoCommit = false,
               // Debug = "consumer,cgrp,topic"
            };

            using var consumer =
    new ConsumerBuilder<Ignore, string>(config)
        .SetPartitionsAssignedHandler((c, partitions) =>
        {
            Console.WriteLine(
                $"Partitions assigned: {string.Join(", ", partitions)}");

            //return partitions;
        })
        .SetPartitionsRevokedHandler((c, partitions) =>
        {
            Console.WriteLine(
                $"Partitions revoked: {string.Join(", ", partitions)}");
        })
        .Build();


            consumer.Subscribe("notification-requested");

            Console.WriteLine("Email Worker started.");
            Console.WriteLine("Waiting for messages...");

            try
            {
                while (!cancellationToken.IsCancellationRequested)
                {
                    var result = consumer.Consume(cancellationToken);

                    Console.WriteLine();
                    Console.WriteLine("Message received!");

                    Console.WriteLine(
                        $"Topic: {result.Topic}");

                    Console.WriteLine(
                        $"Partition: {result.Partition}");

                    Console.WriteLine(
                        $"Offset: {result.Offset}");
                    var messageId =
    $"{result.Topic}-{result.Partition}-{result.Offset}";


                    var notification =
                            JsonSerializer.Deserialize<NotificationRequestedEvent>(
                                result.Message.Value);
                    try
                    {
                        var alreadyProcessed =
    await _idempotencyService.IsProcessedAsync(
        notification.NotificationId);
                        //prevent from duplicate processing of the same notification
                        if (alreadyProcessed)
                        {
                            Console.WriteLine(
                                $"Notification {notification.NotificationId} already processed. Skipping.");

                            consumer.Commit(result);
                            continue;
                        }

                        Console.WriteLine(
                            $"Processing: {notification?.NotificationId} User name: {notification.UserName}  Subject: {notification.Subject}");

                        // Simulate failure
                        if (notification?.Subject == "FAIL")
                        {
                            throw new Exception("Simulated email failure");
                        }
                        await _idempotencyService.MarkProcessedAsync(
    notification.NotificationId,
    TimeSpan.FromHours(24));
                        consumer.Commit(result);
                    }
                    catch (Exception ex)
                    {
                      

                        //if (!_retryCounts.ContainsKey(messageId))
                        //    _retryCounts[messageId] = 0;

                        //_retryCounts[messageId]++;

                        //var retryCount = _retryCounts[messageId];

                    
                        var retryEvent = new NotificationRetryEvent
                        {
                            Notification = notification!,
                            RetryCount = 1,
                            FailedAt = DateTime.Now,
                            Error = ex.Message
                        };
                        //var retryeventStr = JsonSerializer.Serialize(retryEvent);
                        await _kafkaProducer.PublishAsync(
                            KafkaTopics.NotificationRetry,
                            retryEvent,
                            notification!.UserId.ToString(),
                            cancellationToken);

                        Console.WriteLine(
                            "Message published to retry topic.");

                        // IMPORTANT:
                        // Now that retry message is safely published,
                        // commit the original message.
                        consumer.Commit(result);
                    }
                }
            }
            catch (OperationCanceledException)
            {

                consumer.Close();
            }
        }
    }

}
