const API_BASE = "http://127.0.0.1:8000";


/* =========================================================
   GENEL YARDIMCI FONKSİYONLAR
========================================================= */

function escapeHtml(value) {
    if (value === null || value === undefined) {
        return "";
    }

    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function formatAssistantAnswer(text) {

    if (!text) {
        return "";
    }

    let formatted = escapeHtml(text);

    formatted = formatted.replace(/\\\./g, ".");

    formatted = formatted.replace(
        /^###\s+(.+)$/gm,
        "<h3>$1</h3>"
    );

    formatted = formatted.replace(
        /^####\s+(.+)$/gm,
        "<h4>$1</h4>"
    );

    formatted = formatted.replace(
        /\s+-\s+(?=BT\.)/g,
        "<br>• "
    );

    formatted = formatted.replace(
        /\n/g,
        "<br>"
    );

    return formatted;
}

function showLoading(element, message = "EduGuide AI hazırlanıyor...") {
    element.classList.remove("hidden");

    element.innerHTML = `
        <p class="loading">
            ${escapeHtml(message)}
        </p>
    `;
}


function showError(element, message) {
    element.classList.remove("hidden");

    element.innerHTML = `
        <div class="error-message">
            ${escapeHtml(message)}
        </div>
    `;
}


function setButtonLoading(
    button,
    isLoading,
    loadingText = "Hazırlanıyor..."
) {
    if (isLoading) {
        button.dataset.originalText = button.textContent;
        button.textContent = loadingText;
        button.disabled = true;
    } else {
        button.textContent =
            button.dataset.originalText || button.textContent;

        button.disabled = false;
    }
}


async function fetchJson(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(
            `Sunucu hatası: ${response.status}`
        );
    }

    return await response.json();
}


function buildUrl(path, params = {}) {
    const url = new URL(
        `${API_BASE}${path}`
    );

    Object.entries(params).forEach(
        ([key, value]) => {
            if (
                value !== undefined &&
                value !== null &&
                value !== ""
            ) {
                url.searchParams.set(
                    key,
                    value
                );
            }
        }
    );

    return url.toString();
}


/* =========================================================
   MENÜ
========================================================= */

const menuItems = document.querySelectorAll(
    ".menu-item"
);

const pages = document.querySelectorAll(
    ".page"
);


menuItems.forEach((menuItem) => {

    menuItem.addEventListener(
        "click",
        () => {

            const targetPage =
                menuItem.dataset.page;

            menuItems.forEach((item) => {
                item.classList.remove("active");
            });

            pages.forEach((page) => {
                page.classList.remove(
                    "active-page"
                );
            });

            menuItem.classList.add("active");

            const page = document.getElementById(
                targetPage
            );

            if (page) {
                page.classList.add(
                    "active-page"
                );
            }
        }
    );
});

/* =========================================================
   MÜFREDAT ASİSTANI
========================================================= */

const askCurriculumButton =
    document.getElementById(
        "ask-curriculum-btn"
    );

const curriculumResult =
    document.getElementById(
        "curriculum-result"
    );


askCurriculumButton.addEventListener(
    "click",
    async () => {

        const query = document
            .getElementById(
                "curriculum-query"
            )
            .value
            .trim();

        if (!query) {
            showError(
                curriculumResult,
                "Lütfen müfredat hakkında bir soru yazın."
            );

            return;
        }

        setButtonLoading(
            askCurriculumButton,
            true,
            "Yanıt hazırlanıyor..."
        );

        showLoading(
            curriculumResult,
            "Müfredat taranıyor ve yanıt hazırlanıyor..."
        );

        try {

            const url = buildUrl(
                "/ask-curriculum-stream",
                {
                    question: query,
                    top_k: 5
                }
            );

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(
                    `Sunucu hatası: ${response.status}`
                );
            }

            if (!response.body) {
                throw new Error(
                    "Streaming yanıt gövdesi alınamadı."
                );
            }

            const reader =
    response.body.getReader();

const decoder =
    new TextDecoder("utf-8");

let answer = "";
let buffer = "";
let sources = [];

curriculumResult.classList.remove(
    "hidden"
);

curriculumResult.innerHTML = `
    <h3>EduGuide AI Yanıtı</h3>

    <div
        id="streaming-answer"
        class="assistant-answer"
    ></div>

    <div
        id="streaming-sources"
    ></div>
`;

const streamingAnswer =
    document.getElementById(
        "streaming-answer"
    );

const streamingSources =
    document.getElementById(
        "streaming-sources"
    );


function renderSources() {

    if (sources.length === 0) {
        streamingSources.innerHTML = "";
        return;
    }

    const uniquePages = [
        ...new Set(
            sources.map(
                (source) => source.page
            )
        )
    ];

    streamingSources.innerHTML = `
        <h4>Kaynaklar</h4>

        <ul>
            ${uniquePages
                .map(
                    (page) => `
                        <li>
                            Sayfa:
                            ${escapeHtml(page)}
                        </li>
                    `
                )
                .join("")}
        </ul>
    `;
}


while (true) {

    const {
        value,
        done
    } = await reader.read();

    if (done) {
        break;
    }

    buffer += decoder.decode(
        value,
        {
            stream: true
        }
    );

    const lines =
        buffer.split("\n");

    buffer = lines.pop() || "";

    for (const line of lines) {

        if (!line.trim()) {
            continue;
        }

        const event =
            JSON.parse(line);

        if (event.type === "sources") {

            sources =
                event.sources || [];

            renderSources();
        }

        else if (event.type === "token") {

            answer +=
                event.content || "";

            streamingAnswer.innerHTML =
                formatAssistantAnswer(
                    answer
                );
        }

        else if (event.type === "error") {

            throw new Error(
                event.message ||
                "Yanıt oluşturulamadı."
            );
        }
    }
}

        } catch (error) {

            showError(
                curriculumResult,
                "Müfredat asistanına ulaşılamadı."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                askCurriculumButton,
                false
            );
        }
    }
);

/* =========================================================
   ÇOKTAN SEÇMELİ SORU
========================================================= */

const generateQuestionButton =
    document.getElementById(
        "generate-question-btn"
    );

const questionResult =
    document.getElementById(
        "question-result"
    );


generateQuestionButton.addEventListener(
    "click",
    async () => {

        const query = document
            .getElementById(
                "question-query"
            )
            .value
            .trim();

        const questionCount = document
            .getElementById(
                "question-count"
            )
            .value;

        if (!query) {

            showError(
                questionResult,
                "Lütfen bir konu yazın."
            );

            return;
        }

        setButtonLoading(
            generateQuestionButton,
            true,
            "Sorular hazırlanıyor..."
        );

        showLoading(
            questionResult,
            "Sorular oluşturuluyor. Bu işlem biraz sürebilir..."
        );

        try {

            const url = buildUrl(
                "/generate-quiz",
                {
                    query: query,
                    top_k: 5,
                    question_count:
                        questionCount
                }
            );

            const data =
                await fetchJson(url);

            if (data.success === false) {

                showError(
                    questionResult,
                    data.message ||
                    "Sorular oluşturulamadı."
                );

                return;
            }

            const questions =
                data.questions || [];

            if (questions.length === 0) {

                const failedCount =
                    data.failed_question_count || 0;

                showError(
                    questionResult,
                    failedCount > 0
                        ? "Model soruyu oluşturdu ancak kalite kontrolünden geçemedi. Tekrar deneyebilirsiniz."
                        : "Bu konu için soru oluşturulamadı."
                );

                return;
            }

            questionResult.innerHTML = `
                <h3>
                    Oluşturulan Sorular
                </h3>

                ${questions
                    .map(
                        (item, index) => {

                            const question =
                                item.question ||
                                item;

                            const options =
                                question.options ||
                                [];

                            const optionsHtml =
                                options &&
                                typeof options === "object"
                                    ? Object.entries(options)
                                        .map(
                                            ([key, value]) => `
                                                <li>
                                                    <strong>
                                                        ${escapeHtml(key)})
                                                     </strong>
                                                     ${escapeHtml(value)}
                                                </li>
                                            `
                                        )
                                        .join("")
                                    : "";

                            return `
                                <div class="question-card">

                                    <h4>
                                        Soru ${index + 1}
                                    </h4>

                                    <p>
                                        ${escapeHtml(
                                            question.question ||
                                            question.text ||
                                            "Soru"
                                        )}
                                    </p>

                                    <ul class="question-options">
                                        ${optionsHtml}
                                    </ul>

                                    <p class="answer">
                                        Cevap:
                                        ${escapeHtml(
                                            question.correct_answer ||
                                            question.answer ||
                                            "-"
                                        )}
                                    </p>

                                    ${
                                        question.explanation
                                            ? `
                                                <p>
                                                    <strong>
                                                        Açıklama:
                                                    </strong>

                                                    ${escapeHtml(
                                                        question.explanation
                                                    )}
                                                </p>
                                            `
                                            : ""
                                    }

                                </div>
                            `;
                        }
                    )
                    .join("")}
            `;

        } catch (error) {

            showError(
                questionResult,
                "Soru oluşturma servisine ulaşılamadı."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                generateQuestionButton,
                false
            );
        }
    }
);


/* =========================================================
   DOĞRU / YANLIŞ
========================================================= */

const trueFalseButton =
    document.getElementById(
        "generate-true-false-btn"
    );

const trueFalseResult =
    document.getElementById(
        "true-false-result"
    );


trueFalseButton.addEventListener(
    "click",
    async () => {

        const query = document
            .getElementById(
                "true-false-query"
            )
            .value
            .trim();

        const questionCount = document
            .getElementById(
                "true-false-count"
            )
            .value;

        if (!query) {

            showError(
                trueFalseResult,
                "Lütfen bir konu yazın."
            );

            return;
        }

        setButtonLoading(
            trueFalseButton,
            true,
            "Sorular hazırlanıyor..."
        );

        showLoading(
            trueFalseResult,
            "Doğru / yanlış soruları hazırlanıyor..."
        );

        try {

            const url = buildUrl(
                "/generate-true-false",
                {
                    query: query,
                    top_k: 5,
                    question_count:
                        questionCount
                }
            );

            const data = await fetchJson(url);

            if (data.success === false) {

                showError(
                    trueFalseResult,
                    data.message ||
                    "Sorular oluşturulamadı."
                );

                return;
            }

            const questions =
                data.questions || [];

            trueFalseResult.innerHTML = `
                <h3>
                    Doğru / Yanlış Soruları
                </h3>

                ${questions
                    .map(
                        (item, index) => {

                            const question =
                                item.question ||
                                item;

                            const answerText =
                                question.answer === true
                                    ? "Doğru"
                                    : "Yanlış";

                            return `
                                <div class="question-card">

                                    <h4>
                                        ${index + 1}. Soru
                                    </h4>

                                    <p>
                                        ${escapeHtml(
                                            question.statement
                                        )}
                                    </p>

                                    <p class="answer">
                                        Cevap:
                                        ${answerText}
                                    </p>

                                    ${
                                        question.explanation
                                            ? `
                                                <p>
                                                    <strong>
                                                        Açıklama:
                                                    </strong>

                                                    ${escapeHtml(
                                                        question.explanation
                                                    )}
                                                </p>
                                            `
                                            : ""
                                    }

                                </div>
                            `;
                        }
                    )
                    .join("")}
            `;

        } catch (error) {

            showError(
                trueFalseResult,
                "Doğru / yanlış servisine ulaşılamadı."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                trueFalseButton,
                false
            );
        }
    }
);


/* =========================================================
   PLAN GÖSTERİMİ
========================================================= */

function renderPlan(
    element,
    plan,
    adapted = false
) {

    const weeks =
        plan.weeks || [];

    const supports =
        plan.general_supports || [];

    const supportsHtml =
        supports.length > 0
            ? `
                <h4>
                    Genel Öğretimsel Destekler
                </h4>

                <ul>
                    ${supports
                        .map(
                            (support) =>
                                `<li>${escapeHtml(support)}</li>`
                        )
                        .join("")}
                </ul>
            `
            : "";

    const weeksHtml = weeks
        .map(
            (week) => {

                const outcomes =
                    week.outcomes || [];

                const activities =
                    week.adapted_activities ||
                    week.activities ||
                    [];

                const materials =
                    week.materials || [];

                return `
                    <div class="week-card">

                        <h4>
                            ${escapeHtml(
                                week.week
                            )}. Hafta -
                            ${escapeHtml(
                                week.topic
                            )}
                        </h4>

                        <p>
                            <strong>
                                Kazanımlar:
                            </strong>
                        </p>

                        <ul>
                            ${outcomes
                                .map(
                                    (outcome) =>
                                        `<li>${escapeHtml(outcome)}</li>`
                                )
                                .join("")}
                        </ul>

                        <p>
                            <strong>
                                Öğrenme Amacı:
                            </strong>

                            ${escapeHtml(
                                week.objective
                            )}
                        </p>

                        <p>
                            <strong>
                                Etkinlikler:
                            </strong>
                        </p>

                        <ul>
                            ${activities
                                .map(
                                    (activity) =>
                                        `<li>${renderActivity(activity)}</li>`
                                )
                                .join("")}
                        </ul>

                        ${
                            week.instruction_support
                                ? `
                                    <p>
                                        <strong>
                                            Öğretim Desteği:
                                        </strong>

                                        ${escapeHtml(
                                            week.instruction_support
                                        )}
                                    </p>
                                `
                                : ""
                        }

                        ${
                            materials.length > 0
                                ? `
                                    <p>
                                        <strong>
                                            Materyaller:
                                        </strong>
                                    </p>

                                    <ul>
                                        ${materials
                                            .map(
                                                (material) =>
                                                    `<li>${escapeHtml(material)}</li>`
                                            )
                                            .join("")}
                                    </ul>
                                `
                                : ""
                        }

                        <p>
                            <strong>
                                Değerlendirme:
                            </strong>

                            ${escapeHtml(
                                week.assessment
                            )}
                        </p>

                        ${
                            adapted &&
                            week.fallback_used
                                ? `
                                    <p>
                                        <small>
                                            Bu hafta yedek öğretim planı kullanıldı.
                                        </small>
                                    </p>
                                `
                                : ""
                        }

                    </div>
                `;
            }
        )
        .join("");

    element.innerHTML = `
        <h3>
            ${escapeHtml(
                plan.title ||
                "EduGuide AI Ders Planı"
            )}
        </h3>

        ${
            plan.student_support_need
                ? `
                    <p>
                        <strong>
                            Eğitimsel Destek İhtiyacı:
                        </strong>

                        ${escapeHtml(
                            plan.student_support_need
                        )}
                    </p>
                `
                : ""
        }

        ${supportsHtml}

        ${weeksHtml}
    `;
}


function renderActivity(activity) {

    if (typeof activity === "string") {
        return escapeHtml(activity);
    }

    if (
        typeof activity === "object" &&
        activity !== null
    ) {

        let text =
            activity.activity ||
            activity.title ||
            "Etkinlik";

        if (activity.description) {
            text += `: ${activity.description}`;
        }

        if (activity.visual_aids) {
            text += ` — Görsel destek: ${activity.visual_aids}`;
        }

        return escapeHtml(text);
    }

    return escapeHtml(activity);
}


/* =========================================================
   NORMAL DERS PLANI
========================================================= */

const lessonPlanButton =
    document.getElementById(
        "generate-lesson-plan-btn"
    );

const lessonPlanResult =
    document.getElementById(
        "lesson-plan-result"
    );

const lessonDownloads =
    document.getElementById(
        "lesson-plan-downloads"
    );


lessonPlanButton.addEventListener(
    "click",
    async () => {

        const query = document
            .getElementById(
                "lesson-query"
            )
            .value
            .trim();

        const weekCount = document
            .getElementById(
                "lesson-week-count"
            )
            .value;

        if (!query) {

            showError(
                lessonPlanResult,
                "Lütfen bir konu yazın."
            );

            return;
        }

        lessonDownloads.classList.add(
            "hidden"
        );

        setButtonLoading(
            lessonPlanButton,
            true,
            "Plan hazırlanıyor..."
        );

        showLoading(
            lessonPlanResult,
            "Ders planı hazırlanıyor. Bu işlem biraz sürebilir..."
        );

        try {

            const url = buildUrl(
                "/generate-lesson-plan",
                {
                    query: query,
                    week_count: weekCount,
                    top_k: 5
                }
            );

            const data = await fetchJson(url);

            if (data.success === false) {

                showError(
                    lessonPlanResult,
                    data.message ||
                    "Ders planı oluşturulamadı."
                );

                return;
            }

            renderPlan(
                lessonPlanResult,
                data.lesson_plan,
                false
            );

            lessonDownloads.classList.remove(
                "hidden"
            );

        } catch (error) {

            showError(
                lessonPlanResult,
                "Ders planı servisine ulaşılamadı."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                lessonPlanButton,
                false
            );
        }
    }
);


/* =========================================================
   UYARLANMIŞ PLAN
========================================================= */

const adaptedPlanButton =
    document.getElementById(
        "generate-adapted-plan-btn"
    );

const adaptedPlanResult =
    document.getElementById(
        "adapted-plan-result"
    );

const adaptedDownloads =
    document.getElementById(
        "adapted-plan-downloads"
    );


adaptedPlanButton.addEventListener(
    "click",
    async () => {

        const query = document
            .getElementById(
                "adapted-query"
            )
            .value
            .trim();

        const supportNeed = document
            .getElementById(
                "support-need"
            )
            .value
            .trim();

        const weekCount = document
            .getElementById(
                "adapted-week-count"
            )
            .value;

        if (!query) {

            showError(
                adaptedPlanResult,
                "Lütfen bir konu yazın."
            );

            return;
        }

        if (!supportNeed) {

            showError(
                adaptedPlanResult,
                "Lütfen eğitimsel destek ihtiyacını açıklayın."
            );

            return;
        }

        adaptedDownloads.classList.add(
            "hidden"
        );

        setButtonLoading(
            adaptedPlanButton,
            true,
            "Plan hazırlanıyor..."
        );

        showLoading(
            adaptedPlanResult,
            "Uyarlanmış ders planı hazırlanıyor. Birkaç model çağrısı yapılacağı için biraz sürebilir..."
        );

        try {

            const url = buildUrl(
                "/generate-adapted-plan",
                {
                    query: query,
                    support_need: supportNeed,
                    week_count: weekCount,
                    top_k: 5
                }
            );

            const data = await fetchJson(url);

            if (data.success === false) {

                showError(
                    adaptedPlanResult,
                    data.message ||
                    "Uyarlanmış ders planı oluşturulamadı."
                );

                return;
            }

            renderPlan(
                adaptedPlanResult,
                data.adapted_plan,
                true
            );

            adaptedDownloads.classList.remove(
                "hidden"
            );

        } catch (error) {

            showError(
                adaptedPlanResult,
                "Uyarlanmış plan servisine ulaşılamadı."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                adaptedPlanButton,
                false
            );
        }
    }
);


/* =========================================================
   DOSYA İNDİRME
========================================================= */

function downloadFile(
    path,
    params
) {
    const url = buildUrl(
        path,
        params
    );

    window.location.href = url;
}


/* NORMAL PLAN - WORD */

document
    .getElementById(
        "lesson-word-btn"
    )
    .addEventListener(
        "click",
        () => {

            downloadFile(
                "/export-lesson-plan-word",
                {
                    query:
                        document
                            .getElementById(
                                "lesson-query"
                            )
                            .value
                            .trim(),

                    week_count:
                        document
                            .getElementById(
                                "lesson-week-count"
                            )
                            .value,

                    top_k: 5
                }
            );
        }
    );


/* NORMAL PLAN - PDF */

document
    .getElementById(
        "lesson-pdf-btn"
    )
    .addEventListener(
        "click",
        () => {

            downloadFile(
                "/export-lesson-plan-pdf",
                {
                    query:
                        document
                            .getElementById(
                                "lesson-query"
                            )
                            .value
                            .trim(),

                    week_count:
                        document
                            .getElementById(
                                "lesson-week-count"
                            )
                            .value,

                    top_k: 5
                }
            );
        }
    );


/* UYARLANMIŞ PLAN - WORD */

document
    .getElementById(
        "adapted-word-btn"
    )
    .addEventListener(
        "click",
        () => {

            downloadFile(
                "/export-adapted-plan-word",
                {
                    query:
                        document
                            .getElementById(
                                "adapted-query"
                            )
                            .value
                            .trim(),

                    support_need:
                        document
                            .getElementById(
                                "support-need"
                            )
                            .value
                            .trim(),

                    week_count:
                        document
                            .getElementById(
                                "adapted-week-count"
                            )
                            .value,

                    top_k: 5
                }
            );
        }
    );


/* UYARLANMIŞ PLAN - PDF */

document
    .getElementById(
        "adapted-pdf-btn"
    )
    .addEventListener(
        "click",
        () => {

            downloadFile(
                "/export-adapted-plan-pdf",
                {
                    query:
                        document
                            .getElementById(
                                "adapted-query"
                            )
                            .value
                            .trim(),

                    support_need:
                        document
                            .getElementById(
                                "support-need"
                            )
                            .value
                            .trim(),

                    week_count:
                        document
                            .getElementById(
                                "adapted-week-count"
                            )
                            .value,

                    top_k: 5
                }
            );
        }
    );


/* UYARLANMIŞ PLAN - EXCEL */

document
    .getElementById(
        "adapted-excel-btn"
    )
    .addEventListener(
        "click",
        () => {

            downloadFile(
                "/export-adapted-plan-excel",
                {
                    query:
                        document
                            .getElementById(
                                "adapted-query"
                            )
                            .value
                            .trim(),

                    support_need:
                        document
                            .getElementById(
                                "support-need"
                            )
                            .value
                            .trim(),

                    week_count:
                        document
                            .getElementById(
                                "adapted-week-count"
                            )
                            .value,

                    top_k: 5
                }
            );
        }
    );

    /* =========================================================
   MÜFREDAT PDF YÜKLEME VE İNDEKSLEME
========================================================= */

const curriculumFileInput =
    document.getElementById(
        "curriculum-file"
    );

const uploadCurriculumButton =
    document.getElementById(
        "upload-curriculum-btn"
    );

const indexCurriculumButton =
    document.getElementById(
        "index-curriculum-btn"
    );

const curriculumUploadResult =
    document.getElementById(
        "curriculum-upload-result"
    );


uploadCurriculumButton.addEventListener(
    "click",
    async () => {

        const file =
            curriculumFileInput.files[0];

        if (!file) {

            showError(
                curriculumUploadResult,
                "Lütfen bir PDF dosyası seçin."
            );

            return;
        }

        if (
            !file.name
                .toLowerCase()
                .endsWith(".pdf")
        ) {

            showError(
                curriculumUploadResult,
                "Sadece PDF dosyaları yüklenebilir."
            );

            return;
        }

        const formData =
            new FormData();

        formData.append(
            "file",
            file
        );

        setButtonLoading(
            uploadCurriculumButton,
            true,
            "Yükleniyor..."
        );

        indexCurriculumButton.disabled = true;

        showLoading(
            curriculumUploadResult,
            "PDF EduGuide AI'a yükleniyor..."
        );

        try {

            const response = await fetch(
                `${API_BASE}/upload-curriculum`,
                {
                    method: "POST",
                    body: formData
                }
            );

            if (!response.ok) {
                throw new Error(
                    `Sunucu hatası: ${response.status}`
                );
            }

            const data =
                await response.json();

            if (data.success === false) {

                showError(
                    curriculumUploadResult,
                    data.message ||
                    "PDF yüklenemedi."
                );

                return;
            }

            curriculumUploadResult.classList.remove(
                "hidden"
            );

            curriculumUploadResult.innerHTML = `
                <div class="success-message">
                    <strong>
                        PDF başarıyla yüklendi.
                    </strong>

                    <br><br>

                    Dosya:
                    ${escapeHtml(
                        data.filename
                    )}

                    <br><br>

                    Şimdi müfredatı indeksleyebilirsiniz.
                </div>
            `;

            indexCurriculumButton.disabled = false;

        } catch (error) {

            showError(
                curriculumUploadResult,
                "PDF yüklenirken bir hata oluştu."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                uploadCurriculumButton,
                false
            );
        }
    }
);


indexCurriculumButton.addEventListener(
    "click",
    async () => {

        setButtonLoading(
            indexCurriculumButton,
            true,
            "İndeksleniyor..."
        );

        showLoading(
            curriculumUploadResult,
            "PDF okunuyor, parçalara ayrılıyor ve embeddingler hazırlanıyor..."
        );

        try {

            const response = await fetch(
                `${API_BASE}/index-curriculum`,
                {
                    method: "POST"
                }
            );

            if (!response.ok) {
                throw new Error(
                    `Sunucu hatası: ${response.status}`
                );
            }

            const data =
                await response.json();

            if (data.success === false) {

                showError(
                    curriculumUploadResult,
                    data.message ||
                    "Müfredat indekslenemedi."
                );

                return;
            }

            curriculumUploadResult.classList.remove(
                "hidden"
            );

            curriculumUploadResult.innerHTML = `
                <div class="success-message">

                    <strong>
                        Müfredat hazır.
                    </strong>

                    <br><br>

                    Dosya:
                    ${escapeHtml(
                        data.filename
                    )}

                    <br>

                    Oluşturulan parça sayısı:
                    ${escapeHtml(
                        data.chunk_count
                    )}

                    <br><br>

                    Artık Müfredat Asistanı'na
                    bu belge hakkında soru sorabilirsiniz.

                </div>
            `;

        } catch (error) {

            showError(
                curriculumUploadResult,
                "Müfredat indekslenirken bir hata oluştu."
            );

            console.error(error);

        } finally {

            setButtonLoading(
                indexCurriculumButton,
                false
            );
        }
    }
);

/* =========================================================
   DASHBOARD
========================================================= */

const dashboardCards =
    document.querySelectorAll(
        ".clickable-card"
    );


dashboardCards.forEach((card) => {

    card.addEventListener(
        "click",
        () => {

            const target =
                card.dataset.target;

            const menuButton =
                document.querySelector(
                    `.menu-item[data-page="${target}"]`
                );

            if (menuButton) {
                menuButton.click();
            }
        }
    );
});


async function loadDashboardStatus() {

    const systemStatus =
        document.getElementById(
            "system-status"
        );

    const curriculumStatus =
        document.getElementById(
            "curriculum-status"
        );

    try {

        const response = await fetch(
            `${API_BASE}/`
        );

        if (response.ok) {

            systemStatus.textContent =
                "Çevrimiçi";

        } else {

            systemStatus.textContent =
                "Bağlantı sorunu";
        }

    } catch (error) {

        systemStatus.textContent =
            "Çevrimdışı";
    }


    /*
       Şimdilik backend'de özel bir
       curriculum-status endpointimiz yok.

       Müfredat durumunu test-context
       üzerinden kontrol ediyoruz.
    */

    try {

        const url = buildUrl(
            "/test-context",
            {
                query: "müfredat",
                top_k: 1
            }
        );

        const response =
            await fetch(url);

        if (!response.ok) {
            throw new Error();
        }

        const data =
            await response.json();

        if (data.success === false) {

            curriculumStatus.textContent =
                "İndekslenmemiş";

        } else {

            curriculumStatus.textContent =
                "Hazır";
        }

    } catch (error) {

        curriculumStatus.textContent =
            "Durum alınamadı";
    }
}


loadDashboardStatus();