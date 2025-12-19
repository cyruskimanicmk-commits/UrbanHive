# CI/CD Pipeline Setup Guide

This guide explains how to set up the GitHub Actions CI/CD pipeline for automatic testing, building, and deployment to AWS Elastic Beanstalk.

## Overview

The CI/CD pipeline includes:
1. **Test Job**: Runs pytest tests with PostgreSQL and Redis
2. **Lint Job**: Code quality checks (flake8, black, isort)
3. **Build Job**: Creates deployment package
4. **Deploy Jobs**: Deploys to staging and production environments

## Prerequisites

### GitHub Repository
- GitHub repository set up
- Code pushed to repository
- GitHub Actions enabled

### AWS Account Setup

1. **Create AWS Account** (if you don't have one)
2. **Create IAM User** for deployments:
   - Go to AWS Console > IAM > Users
   - Create new user (e.g., `github-actions-deploy`)
   - Attach policies:
     - `AWSElasticBeanstalkFullAccess`
     - `AmazonS3FullAccess` (for Elastic Beanstalk storage)
   - Create Access Key and Secret Key

3. **Create Elastic Beanstalk Application**:
   ```bash
   # Install EB CLI (optional, for manual setup)
   pip install awsebcli
   
   # Initialize EB (in project directory)
   eb init -p python-3.11 marketing-site --region us-east-1
   ```

4. **Create Elastic Beanstalk Environments**:
   - **Staging**: `marketing-site-staging`
   - **Production**: `marketing-site-production`

## GitHub Secrets Configuration

Configure the following secrets in your GitHub repository:

**Settings > Secrets and variables > Actions > New repository secret**

### Required Secrets

1. **AWS_ACCESS_KEY_ID**
   - AWS IAM user access key
   - Example: `AKIAIOSFODNN7EXAMPLE`

2. **AWS_SECRET_ACCESS_KEY**
   - AWS IAM user secret key
   - Example: `wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY`

3. **EB_APPLICATION_NAME**
   - Elastic Beanstalk application name
   - Example: `marketing-site`

4. **EB_STAGING_ENV_NAME**
   - Staging environment name
   - Example: `marketing-site-staging`

5. **EB_PRODUCTION_ENV_NAME**
   - Production environment name
   - Example: `marketing-site-production`

### Optional Secrets

6. **CODECOV_TOKEN** (if using Codecov)
   - Codecov repository token

## Workflow Triggers

The pipeline runs on:

1. **Push to main/master**: Deploys to production
2. **Push to develop**: Deploys to staging
3. **Pull Requests**: Runs tests only (no deployment)
4. **Manual trigger**: Use GitHub Actions UI

## Pipeline Jobs

### 1. Test Job

**Runs on**: All triggers
**Services**: PostgreSQL 15, Redis 7
**Tasks**:
- Install dependencies
- Run database migrations
- Run pytest tests with coverage
- Upload coverage reports

**Environment Variables**:
- Test database configuration
- Test secret key
- Redis URLs

### 2. Lint Job

**Runs on**: All triggers
**Tasks**:
- Check code with flake8
- Check formatting with black
- Check import sorting with isort

### 3. Build Job

**Runs on**: After test and lint pass
**Tasks**:
- Install dependencies
- Collect static files
- Create deployment ZIP package
- Upload artifact

### 4. Deploy Staging

**Runs on**: Push to `develop` branch
**Tasks**:
- Download build artifact
- Configure AWS credentials
- Deploy to Elastic Beanstalk staging
- Wait for health check

### 5. Deploy Production

**Runs on**: Push to `main` or `master` branch
**Tasks**:
- Download build artifact
- Configure AWS credentials
- Deploy to Elastic Beanstalk production
- Wait for health check and deployment

## Elastic Beanstalk Configuration

### Environment Configuration Files

Located in `.ebextensions/`:

1. **django.config**: Main Django settings
2. **01_python.config**: Python and static files configuration
3. **02_environment.config**: Pre-deployment hooks (collectstatic, migrate)
4. **03_celery.config**: Celery worker and beat startup scripts

### Required Environment Variables in EB

Set these in Elastic Beanstalk Console > Configuration > Software:

```
SECRET_KEY=<your-secret-key>
DEBUG=False
ALLOWED_HOSTS=<your-domain.com>
USE_POSTGRES=True
DB_NAME=<database-name>
DB_USER=<database-user>
DB_PASSWORD=<database-password>
DB_HOST=<rds-endpoint>
DB_PORT=5432
CELERY_BROKER_URL=redis://<elasticache-endpoint>:6379/0
CELERY_RESULT_BACKEND=redis://<elasticache-endpoint>:6379/0
```

## Deployment Process

### Automatic Deployment

1. **Push code to branch**:
   ```bash
   git push origin develop  # Deploys to staging
   git push origin main     # Deploys to production
   ```

2. **GitHub Actions runs**:
   - Tests execute
   - Build package created
   - Deployment to EB

3. **Monitor deployment**:
   - Check GitHub Actions tab
   - Check AWS Elastic Beanstalk console

### Manual Deployment

1. Go to GitHub repository
2. Click **Actions** tab
3. Select **CI/CD Pipeline** workflow
4. Click **Run workflow**
5. Select branch and click **Run workflow**

## Monitoring Deployments

### GitHub Actions

- View workflow runs: **Actions** tab
- Check job logs: Click on workflow run
- View artifacts: Download build packages

### AWS Elastic Beanstalk

- Environment dashboard: Shows deployment status
- Events: Deployment events and errors
- Logs: Application and server logs
- Health: Environment health status

## Troubleshooting

### Tests Fail

1. **Check test logs** in GitHub Actions
2. **Verify environment variables** are set correctly
3. **Check database connection** in test job
4. **Run tests locally**:
   ```bash
   pytest
   ```

### Build Fails

1. **Check build logs** in GitHub Actions
2. **Verify requirements.txt** is correct
3. **Check for missing dependencies**
4. **Test build locally**:
   ```bash
   python manage.py collectstatic --noinput
   ```

### Deployment Fails

1. **Check AWS credentials** in GitHub secrets
2. **Verify EB application/environment names** are correct
3. **Check EB logs** in AWS console
4. **Verify IAM permissions** for deployment user
5. **Check EB environment health** in AWS console

### Common Issues

#### "Application version does not exist"

- Ensure build artifact is uploaded correctly
- Check deployment package size (EB has limits)

#### "Environment update failed"

- Check EB configuration files
- Review EB events in AWS console
- Verify environment variables

#### "Health check failed"

- Check application logs
- Verify environment variables
- Check database connectivity
- Review Celery configuration

## Environment-Specific Configuration

### Staging Environment

- Branch: `develop`
- Environment: Staging EB environment
- Auto-deploys on push to `develop`

### Production Environment

- Branch: `main` or `master`
- Environment: Production EB environment
- Auto-deploys on push to `main`
- Requires all tests to pass

## Security Best Practices

1. **Secrets Management**:
   - Never commit secrets to repository
   - Use GitHub Secrets for sensitive data
   - Rotate AWS keys regularly

2. **IAM Permissions**:
   - Use principle of least privilege
   - Separate IAM user for CI/CD
   - Use IAM roles when possible

3. **Environment Variables**:
   - Store sensitive values in EB environment variables
   - Never commit `.env` files
   - Use AWS Secrets Manager for production secrets

4. **Code Review**:
   - Require PR reviews before merge
   - Run tests on all PRs
   - Prevent direct pushes to main

## Performance Optimization

### Build Caching

- Python dependencies are cached
- Reduces build time for subsequent runs

### Parallel Jobs

- Test and Lint jobs run in parallel
- Build waits for both to complete

### Deployment Optimization

- Only deploy when tests pass
- Use health checks to ensure deployment success
- Rollback automatically on failure (configure in EB)

## Additional Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [AWS Elastic Beanstalk Documentation](https://docs.aws.amazon.com/elasticbeanstalk/)
- [EB Deploy Action](https://github.com/einaregilsson/beanstalk-deploy)
- [AWS CLI Documentation](https://docs.aws.amazon.com/cli/)

## Support

For issues or questions:
1. Check GitHub Actions logs
2. Review AWS EB logs
3. Consult documentation
4. Check AWS support forums

