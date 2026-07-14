import type { TutorResponse } from "../types/tutor";

interface TutorResponseCardProps {
  response: TutorResponse;
}

export function TutorResponseCard({ response }: TutorResponseCardProps) {
  return (
    <article className="response-card" aria-labelledby="tutor-response-title">
      <p className="eyebrow">Tutor response</p>
      <h2 id="tutor-response-title" lang="de">
        {response.german}
      </h2>

      {response.english_explanation && (
        <section>
          <h3>Explanation</h3>
          <p>{response.english_explanation}</p>
        </section>
      )}

      {response.corrections.length > 0 && (
        <section>
          <h3>Correction</h3>
          {response.corrections.map((correction) => (
            <div className="learning-item" key={`${correction.original}-${correction.corrected}`}>
              <p className="muted" lang="de">
                {correction.original}
              </p>
              <p className="corrected" lang="de">
                {correction.corrected}
              </p>
              <p>{correction.explanation}</p>
            </div>
          ))}
        </section>
      )}

      {response.examples.length > 0 && (
        <section>
          <h3>Examples</h3>
          <ul className="learning-list">
            {response.examples.map((example) => (
              <li key={`${example.german}-${example.english}`}>
                <strong lang="de">{example.german}</strong>
                <span>{example.english}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {response.vocabulary.length > 0 && (
        <section>
          <h3>Vocabulary</h3>
          <dl className="vocabulary-list">
            {response.vocabulary.map((item) => (
              <div key={`${item.term}-${item.meaning}`}>
                <dt lang="de">{item.term}</dt>
                <dd>{item.meaning}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      {response.follow_up_question && (
        <p className="follow-up" lang="de">
          {response.follow_up_question}
        </p>
      )}
    </article>
  );
}

