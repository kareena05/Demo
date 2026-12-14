using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Domain.Enums
{
    public enum NotificationType
    {
        OrderCreated,
        PaymentSuccessful,
        PaymentFailed,
        OrderShipped,
        OrderDelivered,
        PasswordReset
    }
}
