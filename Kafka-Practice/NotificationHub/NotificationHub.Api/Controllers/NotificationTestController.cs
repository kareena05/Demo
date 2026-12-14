using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using NotificationHub.Application.Constants;
using NotificationHub.Application.Events;
using NotificationHub.Application.Interfaces;
using NotificationHub.Domain.Enums;

namespace NotificationHub.Api.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class NotificationTestController : ControllerBase
    {
        private readonly IKafkaProducer _kafkaProducer;

        public NotificationTestController(IKafkaProducer kafkaProducer)
        {
            _kafkaProducer = kafkaProducer;
        }

        [HttpPost("test/username/subject")]
        public async Task<IActionResult> Test(CancellationToken cancellationToken,string username,string Subject="Order Confirmed")
        {
            var notification = new NotificationRequestedEvent
            {
                NotificationId = Guid.NewGuid(),
                UserId = Guid.NewGuid(),
                UserName = username,
                Type = NotificationType.OrderCreated,
                Channel = NotificationChannel.Email,
                Subject = Subject,
                Message = "Your order has been successfully confirmed.",
                CreatedAt = DateTime.UtcNow
            };

            await _kafkaProducer.PublishAsync(
                KafkaTopics.NotificationRequested,
                notification,
                notification.UserName,
                cancellationToken);

            return Ok(notification);
        }
    }
}
