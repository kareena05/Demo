using NotificationHub.Domain.Enums;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Domain.Entities
{

    public class Notification
    {
        public Guid Id { get; set; }

        public Guid UserId { get; set; }

        public NotificationType Type { get; set; }

        public NotificationChannel Channel { get; set; }

        public string Subject { get; set; } = default!;

        public string Message { get; set; } = default!;

        public NotificationStatus Status { get; set; }

        public int RetryCount { get; set; }

        public DateTime CreatedAt { get; set; }

        public DateTime? SentAt { get; set; }
    }
}
