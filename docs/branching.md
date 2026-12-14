# Branches and pull requests

## Long-lived branches

Code moves one way: `feature/…` → `develop` → `qa` → `staging` → `main`.

| Branch | Purpose | Gets code from | Merge method |
|---|---|---|---|
| `develop` | Everyone's finished work comes together | `feature/…`, `bugfix/…` | Squash |
| `qa` | Testers check features on the test server | `develop` | Merge commit |
| `staging` | Copy of the live system on AWS; final check and supervisor demo | `qa` | Merge commit |
| `main` | Live version; every release is tagged (`v0.1.0`) | `staging`, `hotfix/…` | Merge commit |

Nobody pushes directly to these branches. Every change goes through a pull request with one approval.

## Short-lived branches

Name: `type/JIRA-KEY-short-name`, lowercase words joined by hyphens, Jira key in capitals.

| Type | Start from | Example |
|---|---|---|
| `feature/` | `develop` | `feature/SCRUM-19-staff-account-request` |
| `bugfix/` | `develop` | `bugfix/SCRUM-52-login-redirect` |
| `hotfix/` | `main` | `hotfix/SCRUM-80-alert-email-crash` |
| `chore/` | `develop` | `chore/SCRUM-164-jenkins-pipeline` |

A hotfix gets two pull requests from the same branch: one into `main` (merge) and one into `develop` (squash).
Delete the branch after it is merged.

## Daily flow

```powershell
git switch develop
git pull
git switch -c feature/SCRUM-19-staff-account-request
# ... work, commit often ...
git push -u origin feature/SCRUM-19-staff-account-request
# open a pull request into develop on GitHub
```

Before opening the pull request, bring in the latest `develop`:

```powershell
git fetch origin
git merge origin/develop
```
