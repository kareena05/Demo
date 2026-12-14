using NotificationHub.Domain.Enums;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Application.Events
{
    public class NotificationRequestedEvent
    {
        public Guid NotificationId { get; set; }

        public Guid UserId { get; set; }

        public string UserName { get; set; }

        public string Priority { get; set; } = "High";

        public NotificationType Type { get; set; }

        public NotificationChannel Channel { get; set; }

        public string Subject { get; set; } = default!;

        public string Message { get; set; } = default!;

        public DateTime CreatedAt { get; set; }
    }
}
