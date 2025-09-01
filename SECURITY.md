# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability within ThaiAMB, please send an email to security@thaiamb.com. All security vulnerabilities will be promptly addressed.

## Security Features

### Authentication & Authorization
- **Admin Panel**: Protected with session-based authentication
- **Password Hashing**: Uses bcrypt for secure password storage
- **Session Management**: Secure session handling with configurable timeouts
- **Access Control**: Role-based access control for admin functions

### Input Validation & Sanitization
- **Form Validation**: WTForms validation for all user inputs
- **XSS Prevention**: Input sanitization and output encoding
- **SQL Injection Protection**: SQLAlchemy ORM with parameterized queries
- **File Upload Security**: Restricted file types and size limits

### Security Headers
- **Content Security Policy (CSP)**: Restricts resource loading
- **X-Frame-Options**: Prevents clickjacking attacks
- **X-Content-Type-Options**: Prevents MIME type sniffing
- **X-XSS-Protection**: Additional XSS protection
- **Strict-Transport-Security**: Enforces HTTPS in production

### Rate Limiting
- **Request Throttling**: Limits repeated requests from same IP
- **Login Attempts**: Prevents brute force attacks
- **API Rate Limiting**: Configurable limits for public endpoints

### Data Protection
- **Database Encryption**: SQLite database with access controls
- **Session Security**: Secure cookie settings
- **Environment Variables**: Sensitive configuration externalized
- **Logging**: Security event logging without sensitive data

## Security Best Practices

### For Developers
1. **Never commit secrets** to version control
2. **Use environment variables** for sensitive configuration
3. **Validate all inputs** before processing
4. **Sanitize outputs** to prevent XSS
5. **Keep dependencies updated** regularly

### For Administrators
1. **Change default passwords** immediately after installation
2. **Use HTTPS** in production environments
3. **Regular backups** of database and configuration
4. **Monitor logs** for suspicious activity
5. **Update regularly** to latest security patches

### For Users
1. **Use strong passwords** for admin accounts
2. **Log out** when finished with admin panel
3. **Report suspicious activity** immediately
4. **Keep browser updated** for security patches

## Security Checklist

### Installation
- [ ] Change default admin credentials
- [ ] Configure HTTPS in production
- [ ] Set secure SECRET_KEY
- [ ] Configure firewall rules
- [ ] Set up monitoring and logging

### Regular Maintenance
- [ ] Update dependencies monthly
- [ ] Review access logs weekly
- [ ] Backup database daily
- [ ] Test security features monthly
- [ ] Review security policy quarterly

### Incident Response
- [ ] Document security incidents
- [ ] Assess impact and scope
- [ ] Implement immediate fixes
- [ ] Notify affected users
- [ ] Review and improve security measures

## Compliance

ThaiAMB follows security best practices and standards:
- **OWASP Top 10** compliance
- **GDPR** data protection principles
- **ISO 27001** security framework guidelines
- **NIST Cybersecurity Framework** alignment

## Contact

- **Security Team**: security@thaiamb.com
- **Emergency**: +66-XX-XXX-XXXX
- **PGP Key**: [Available upon request]

---

**Note**: This security policy is regularly reviewed and updated. Last updated: September 2025
