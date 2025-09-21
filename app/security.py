from functools import wraps
from flask import abort
from flask_login import current_user

def require_permission(permission: str, *, employee_id_getter=None):
    """
    permission examples:
      - 'employees:write'         (Admin/HR)
      - 'employees:read'          (Admin/HR/Manager)
      - 'employees:write-self'    (Employee self)
      - 'employees:read-self'     (Employee self)
      - 'attendance:write'        (Admin/HR)
      - 'attendance:write-team'   (Manager for their team)
      - 'attendance:read'         (Admin/HR/Manager)
      - 'attendance:read-self'    (Employee self)
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)

            target_emp_id = None
            if employee_id_getter:
                try:
                    target_emp_id = employee_id_getter(kwargs)
                except Exception:
                    target_emp_id = None

            # direct
            if current_user.can(permission, target_employee_id=target_emp_id):
                return fn(*args, **kwargs)
            # try self scope
            if current_user.can(permission + "-self", target_employee_id=target_emp_id):
                return fn(*args, **kwargs)
            # try team scope
            if current_user.can(permission + "-team", target_employee_id=target_emp_id):
                return fn(*args, **kwargs)

            abort(403)
        return wrapper
    return decorator
