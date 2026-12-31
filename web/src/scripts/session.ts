/** Staff sign-in against Amazon Cognito, without any SDK. */
import { ApiError } from "./dom";

export interface Config { demo?: boolean; region?: string; client_id?: string }
export const config: Config = await fetch("/config.json").then((r) => r.json()).catch(() => ({}));

const KEY = "kirothon-kit-token";
export const token = () => sessionStorage.getItem(KEY) ?? "";
export const saveToken = (value: string) => sessionStorage.setItem(KEY, value);
export const signOut = () => sessionStorage.removeItem(KEY);

interface Answer { AuthenticationResult?: { IdToken: string }; ChallengeName?: string; Session?: string; __type?: string }

async function cognito(action: string, body: object, denied = "wrong_password"): Promise<Answer> {
  const response = await fetch(`https://cognito-idp.${config.region}.amazonaws.com/`, {
    method: "POST",
    headers: { "content-type": "application/x-amz-json-1.1", "x-amz-target": `AWSCognitoIdentityProviderService.${action}` },
    body: JSON.stringify({ ClientId: config.client_id, ...body }),
  }).catch(() => { throw new ApiError("unknown"); });
  const answer: Answer = await response.json();
  if (response.ok) return answer;
  const type = answer.__type ?? "";
  throw new ApiError(/InvalidPassword/.test(type) ? "weak_password" : /CodeMismatch|ExpiredCode/.test(type) ? "wrong_code"
    : /LimitExceeded|TooMany/.test(type) ? "too_many" : /NotAuthorized|UserNotFound/.test(type) ? denied : "unknown");
}

/** Resolves to a session id when the person must choose a new password first. */
export async function signIn(email: string, password: string): Promise<string | undefined> {
  const answer = await cognito("InitiateAuth", {
    AuthFlow: "USER_PASSWORD_AUTH", AuthParameters: { USERNAME: email, PASSWORD: password },
  });
  if (answer.ChallengeName === "NEW_PASSWORD_REQUIRED") return answer.Session;
  if (!answer.AuthenticationResult) throw new ApiError("unknown");
  saveToken(answer.AuthenticationResult.IdToken);
}

export async function newPassword(email: string, password: string, session: string) {
  const answer = await cognito("RespondToAuthChallenge", {
    ChallengeName: "NEW_PASSWORD_REQUIRED", Session: session, ChallengeResponses: { USERNAME: email, NEW_PASSWORD: password },
  });
  if (!answer.AuthenticationResult) throw new ApiError("unknown");
  saveToken(answer.AuthenticationResult.IdToken);
}

/** Cognito emails a code. It says the same for an address without an account, so nobody can use it to find accounts. */
export const sendCode = (email: string) => cognito("ForgotPassword", { Username: email }, "invitation_first");

export async function resetPassword(email: string, code: string, password: string) {
  await cognito("ConfirmForgotPassword", { Username: email, ConfirmationCode: code, Password: password });
  await signIn(email, password);
}
