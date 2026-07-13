let categorySelectInstance;
let searchCategorySelectInstance;
let searchStatusSelectInstance;
let isUpdatingForm = false;

// Debounce helper
function debounce(func, wait) {
    let timeout;
    return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

// Helper: Toggle Modal Width & Dual Column Layout
function toggleModalLayout(isDual) {
    const modalContent = document.getElementById('repairModalContent');
    const leftCol = document.getElementById('modalLeftColumn');
    const rightCol = document.getElementById('modalRightColumn');
    if (!modalContent) return;

    if (isDual) {
        modalContent.classList.remove('max-w-2xl');
        modalContent.classList.add('max-w-5xl');
        if (leftCol) {
            leftCol.classList.remove('lg:col-span-12');
            leftCol.classList.add('lg:col-span-7');
        }
        if (rightCol) {
            rightCol.classList.remove('hidden');
        }
    } else {
        modalContent.classList.remove('max-w-5xl');
        modalContent.classList.add('max-w-2xl');
        if (leftCol) {
            leftCol.classList.remove('lg:col-span-7');
            leftCol.classList.add('lg:col-span-12');
        }
        if (rightCol) {
            rightCol.classList.add('hidden');
        }
    }
}

// Helper: Set Asset Input Fields Value and ReadOnly attribute
function setAssetFields(data, isReadOnly) {
    const fieldIds = ['id_project_name', 'id_lifespan', 'id_budget_source', 'id_model_name', 'id_property_detail'];
    fieldIds.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.value = data ? (data[id.replace('id_', '')] || '') : '';
            el.readOnly = isReadOnly;

            // 視覺隱喻優化：唯讀狀態加上灰色底，並移除 focus 狀態的 border 與外觀
            if (isReadOnly) {
                el.classList.add('bg-[#f5f5f7]', 'text-[#86868b]', 'border-black/5', 'cursor-not-allowed', 'select-none');
                el.classList.remove('bg-white', 'border-[#d2d2d7]', 'focus:border-primary', 'focus:ring-primary');
            } else {
                el.classList.remove('bg-[#f5f5f7]', 'text-[#86868b]', 'border-black/5', 'cursor-not-allowed', 'select-none');
                el.classList.add('bg-white', 'border-[#d2d2d7]', 'focus:border-primary', 'focus:ring-primary');
            }

            // 動態加上/移除 Label 旁的鎖定圖示
            const label = document.querySelector(`label[for="${id}"]`);
            if (label) {
                let lockIcon = label.querySelector('.fa-lock');
                if (isReadOnly) {
                    if (!lockIcon) {
                        label.insertAdjacentHTML('beforeend', ' <i class="fa-solid fa-lock text-[#86868b]/60 ml-1.5 text-[11px]" title="唯讀資訊"></i>');
                    }
                } else {
                    if (lockIcon) {
                        lockIcon.remove();
                    }
                }
            }
        }
    });
}

// Helper: Handle category slim select setting & state
function setCategorySelect(value, isDisabled) {
    const catSelect = document.getElementById('id_category');
    if (categorySelectInstance) {
        categorySelectInstance.setSelected(value);
        if (isDisabled) {
            categorySelectInstance.disable();
        } else {
            categorySelectInstance.enable();
        }
    } else if (catSelect) {
        catSelect.value = value;
        catSelect.disabled = isDisabled;
    }
}

// Modal Logic
function openRepairModal() {
    const modal = document.getElementById('repairModal');
    const modalContent = document.getElementById('repairModalContent');
    if (!modal || !modalContent) return;

    toggleModalLayout(false);

    const warning = document.getElementById('no-unit-warning');
    const form = document.getElementById('repair-form');

    if (warning && form) {
        const isNoUnit = warning.getAttribute('data-is-no-unit') === 'true';
        if (isNoUnit) {
            warning.classList.remove('hidden');
            form.classList.add('hidden');
        } else {
            warning.classList.add('hidden');
            form.classList.remove('hidden');

            // Reset form and UI
            form.reset();
            resetPhotoUploader();
            const uploadSection = document.querySelector('.space-y-3:has(#photo-upload-grid)');
            if (uploadSection) uploadSection.classList.remove('hidden');
            form.setAttribute('action', '/repairs/create/');
            document.getElementById('id_device_sn').readOnly = false;
            setCategorySelect('', false);
            document.getElementById('id_issue_description').readOnly = false;

            // 顯示資產欄位，並清空與允許編輯
            const assetSection = document.getElementById('asset-info-section');
            if (assetSection) {
                assetSection.classList.remove('hidden');
            }
            const assetTitle = document.getElementById('asset-info-title');
            if (assetTitle) {
                assetTitle.innerHTML = '<i class="fa-solid fa-circle-info text-primary"></i> 資產資訊';
            }

            setAssetFields(null, false);

            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.style.display = 'flex';
                submitBtn.textContent = '送出申請';
            }

            document.querySelector('#repairModalContent h2').textContent = "申請設備維護";
            document.querySelector('#repairModalContent p').textContent = "填寫表單以發起設備維修申請";

            const userReviewForm = document.getElementById('user-review-form');
            if (userReviewForm) userReviewForm.classList.add('hidden');
        }
    }

    modal.classList.remove('hidden');
    modal.classList.add('flex');
    // small delay for transition
    setTimeout(() => {
        modalContent.classList.remove('scale-95', 'opacity-0');
        modalContent.classList.add('scale-100', 'opacity-100');
    }, 10);
}

function viewRepairModal(id, deviceSn, categoryId, categoryName, issueDescription, status, modelName, projectName, lifespan, budget, property) {
    const modal = document.getElementById('repairModal');
    const modalContent = document.getElementById('repairModalContent');
    if (!modal || !modalContent) return;

    toggleModalLayout(true);

    const warning = document.getElementById('no-unit-warning');
    const form = document.getElementById('repair-form');
    if (warning && form) {
        // Force show form for viewing
        warning.classList.add('hidden');
        form.classList.remove('hidden');
    }

    // Populate form
    document.getElementById('id_device_sn').value = deviceSn;

    const catSelect = document.getElementById('id_category');
    let selectedVal = '';
    if (categoryId) {
        selectedVal = categoryId;
    } else if (catSelect) {
        const opt = Array.from(catSelect.options).find(o => o.text === categoryName);
        if (opt) selectedVal = opt.value;
    }
    setCategorySelect(selectedVal, true);

    document.getElementById('id_issue_description').value = issueDescription;

    // Show asset info
    const assetSection = document.getElementById('asset-info-section');
    if (projectName || modelName || lifespan || budget || property) {
        if (assetSection) {
            assetSection.classList.remove('hidden');
        }
        const assetTitle = document.getElementById('asset-info-title');
        if (assetTitle) {
            assetTitle.innerHTML = '<i class="fa-solid fa-circle-info text-primary"></i> 資產資訊（檢視唯讀）';
        }

        const data = {
            project_name: projectName || '',
            lifespan: lifespan || '',
            budget_source: budget || '',
            model_name: modelName || '',
            property_detail: property || ''
        };
        setAssetFields(data, true);
    } else {
        if (assetSection) {
            assetSection.classList.add('hidden');
        }
    }

    // Hide photo upload grid in view mode
    const uploadSection = document.querySelector('.space-y-3:has(#photo-upload-grid)');
    if (uploadSection) uploadSection.classList.add('hidden');

    // Set readonly state
    document.getElementById('id_device_sn').readOnly = true;
    document.getElementById('id_issue_description').readOnly = true;

    const submitBtn = document.querySelector('#repair-form button[type="submit"]');
    if (submitBtn) submitBtn.style.display = 'none';

    document.querySelector('#repairModalContent h2').textContent = "檢視設備維護";
    document.querySelector('#repairModalContent p').textContent = "檢視報修申請內容（" + status + "）";

    const userReviewForm = document.getElementById('user-review-form');
    if (userReviewForm) {
        if (status === '待審核') {
            userReviewForm.classList.remove('hidden');
            userReviewForm.setAttribute('action', `/repairs/repairs/${id}/review/`);
            document.getElementById('review_note').value = '';
        } else {
            userReviewForm.classList.add('hidden');
        }
    }

    // Fetch timeline data and render
    const timelineFlow = document.getElementById('timeline-flow');
    if (timelineFlow) {
        timelineFlow.innerHTML = `
            <div class="flex items-center gap-2 text-muted text-[14px]">
                <i class="fa-solid fa-circle-notch animate-spin text-primary"></i> 讀取時間軸中...
            </div>
        `;

        fetch(`/repairs/repairs/${id}/timeline/`)
            .then(response => {
                if (!response.ok) throw new Error('Network response was not ok');
                return response.json();
            })
            .then(data => {
                timelineFlow.innerHTML = '';

                // Handle view photos gallery
                const photoGallery = document.getElementById('modal-photo-gallery');
                const photosContainer = document.getElementById('modal-photos-container');
                if (photoGallery && photosContainer) {
                    photosContainer.innerHTML = '';
                    let hasPhotos = false;

                    ['photo_1', 'photo_2', 'photo_3'].forEach(key => {
                        const url = data[key];
                        if (url) {
                            hasPhotos = true;
                            const imgHtml = `
                                <a href="${url}" class="glightbox-modal-img block aspect-square rounded-xl overflow-hidden border border-black/5 hover:scale-105 transition-transform duration-200 cursor-pointer" data-gallery="modal-photos" style="box-shadow: rgba(0, 0, 0, 0.08) 0px 4px 12px;">
                                    <img src="${url}" class="w-full h-full object-cover">
                                </a>
                            `;
                            photosContainer.insertAdjacentHTML('beforeend', imgHtml);
                        }
                    });

                    if (hasPhotos) {
                        photoGallery.classList.remove('hidden');
                        if (typeof GLightbox !== 'undefined') {
                            GLightbox({
                                selector: '.glightbox-modal-img',
                                loop: true,
                                zoomable: true,
                                draggable: true
                            });
                        }
                    } else {
                        photoGallery.classList.add('hidden');
                    }
                }

                if (data.timelines && data.timelines.length > 0) {
                    data.timelines.forEach((item, index) => {
                        const isLatest = index === data.timelines.length - 1;
                        const dotColorClass = isLatest ? 'bg-primary ring-4 ring-primary/20' : 'bg-[#d2d2d7]';

                        const timeStr = item.create_time || '';
                        const handler = item.handler_name ? `處理人：${item.handler_name}` : '';
                        const noteHtml = item.note ? `<p class="text-[13px] text-[#1d1d1f] bg-[#f5f5f7] p-3 rounded-lg mt-1.5 leading-relaxed break-words">${item.note}</p>` : '';

                        const itemHtml = `
                            <div class="relative group">
                                <!-- Bullet -->
                                <div class="absolute -left-6 -translate-x-1/2 top-1.5 w-[9px] h-[9px] rounded-full ${dotColorClass}"></div>
                                <!-- Content -->
                                <div class="space-y-1">
                                    <div class="flex items-center justify-between">
                                        <span class="text-[15px] font-semibold text-[#1d1d1f]">${item.status}</span>
                                        <span class="text-[12px] text-muted">${timeStr}</span>
                                    </div>
                                    ${handler ? `<p class="text-[13px] text-muted">${handler}</p>` : ''}
                                    ${noteHtml}
                                </div>
                            </div>
                        `;
                        timelineFlow.insertAdjacentHTML('beforeend', itemHtml);
                    });
                } else {
                    timelineFlow.innerHTML = '<p class="text-muted text-[14px]">無時間軸資料</p>';
                }
            })
            .catch(error => {
                console.error('Timeline error:', error);
                timelineFlow.innerHTML = '<p class="text-red-500 text-[14px]">讀取時間軸失敗</p>';
            });
    }

    modal.classList.remove('hidden');
    modal.classList.add('flex');
    setTimeout(() => {
        modalContent.classList.remove('scale-95', 'opacity-0');
        modalContent.classList.add('scale-100', 'opacity-100');
    }, 10);
}

function closeRepairModal() {
    const modal = document.getElementById('repairModal');
    const modalContent = document.getElementById('repairModalContent');
    if (!modal || !modalContent) return;

    modalContent.classList.remove('scale-100', 'opacity-100');
    modalContent.classList.add('scale-95', 'opacity-0');
    setTimeout(() => {
        modal.classList.add('hidden');
        modal.classList.remove('flex');
    }, 200);
}

function editRepairModal(id, deviceSn, categoryId, categoryName, issueDescription, status, modelName, projectName, lifespan, budget, property) {
    const modal = document.getElementById('repairModal');
    const modalContent = document.getElementById('repairModalContent');
    if (!modal || !modalContent) return;

    toggleModalLayout(false); // Single column for edit mode

    const warning = document.getElementById('no-unit-warning');
    const form = document.getElementById('repair-form');
    if (warning && form) {
        warning.classList.add('hidden');
        form.classList.remove('hidden');
        form.setAttribute('action', `/repairs/repairs/${id}/update/`);

        // Show photo upload grid and reset
        resetPhotoUploader();
        const uploadSection = document.querySelector('.space-y-3:has(#photo-upload-grid)');
        if (uploadSection) uploadSection.classList.remove('hidden');

        // Fetch existing photos to populate
        fetch(`/repairs/repairs/${id}/timeline/`)
            .then(response => response.json())
            .then(data => {
                ['photo_1', 'photo_2', 'photo_3'].forEach((key, index) => {
                    const url = data[key];
                    const i = index + 1;
                    const previewCard = document.getElementById(`preview-card-${i}`);
                    const imgPreview = document.getElementById(`img-preview-${i}`);
                    const deleteFlag = document.getElementById(`delete-flag-${i}`);

                    if (url) {
                        if (imgPreview) imgPreview.src = url;
                        if (previewCard) previewCard.classList.remove('hidden');
                        if (deleteFlag) deleteFlag.value = 'false';
                    }
                });
                updateUploadTriggerVisibility();
            })
            .catch(err => console.error("Error pre-populating photos in edit mode:", err));
    }

    // Populate form
    document.getElementById('id_device_sn').value = deviceSn;

    const catSelect = document.getElementById('id_category');
    let selectedVal = '';
    if (categoryId) {
        selectedVal = categoryId;
    } else if (catSelect) {
        const opt = Array.from(catSelect.options).find(o => o.text === categoryName);
        if (opt) selectedVal = opt.value;
    }
    setCategorySelect(selectedVal, false);

    document.getElementById('id_issue_description').value = issueDescription;

    // Show asset info and make it editable
    const assetSection = document.getElementById('asset-info-section');
    if (assetSection) {
        assetSection.classList.remove('hidden');
    }
    const assetTitle = document.getElementById('asset-info-title');
    if (assetTitle) {
        assetTitle.innerHTML = '<i class="fa-solid fa-circle-info text-primary"></i> 資產資訊';
    }

    const data = {
        project_name: projectName || '',
        lifespan: lifespan || '',
        budget_source: budget || '',
        model_name: modelName || '',
        property_detail: property || ''
    };
    setAssetFields(data, false);

    // Set editable state
    document.getElementById('id_device_sn').readOnly = false;
    document.getElementById('id_issue_description').readOnly = false;

    const submitBtn = document.querySelector('#repair-form button[type="submit"]');
    if (submitBtn) {
        submitBtn.style.display = 'flex';
        submitBtn.textContent = '儲存修改';
    }

    document.querySelector('#repairModalContent h2').textContent = "修改設備維護申請";
    document.querySelector('#repairModalContent p').textContent = "修改您的設備維護申請內容";

    const userReviewForm = document.getElementById('user-review-form');
    if (userReviewForm) userReviewForm.classList.add('hidden');

    modal.classList.remove('hidden');
    modal.classList.add('flex');
    setTimeout(() => {
        modalContent.classList.remove('scale-95', 'opacity-0');
        modalContent.classList.add('scale-100', 'opacity-100');
    }, 10);
}

function deleteRepair(id) {
    if (confirm('您確定要刪除這筆報修申請嗎？此動作將無法復原。')) {
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = `/repairs/repairs/${id}/delete/`;

        // Add CSRF token
        const csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrfmiddlewaretoken';
        const csrfTokenEl = document.querySelector('[name=csrfmiddlewaretoken]');
        if (csrfTokenEl) {
            csrfInput.value = csrfTokenEl.value;
        }
        form.appendChild(csrfInput);

        document.body.appendChild(form);
        form.submit();
    }
}

// Handle hash on load to open modal if #create
document.addEventListener('DOMContentLoaded', function () {
    if (window.location.hash === '#create') {
        openRepairModal();
        // Optional: remove hash without reloading
        history.replaceState(null, null, ' ');
    }
});

// Asset Lookup Logic
document.addEventListener('DOMContentLoaded', function () {
    const snInput = document.getElementById('id_device_sn');
    if (!snInput) return; // Only execute if the form exists (handles the no_unit case)

    const categorySelect = document.getElementById('id_category');
    const spinner = document.getElementById('lookup-spinner');
    const statusText = document.getElementById('lookup-status');
    const assetSection = document.getElementById('asset-info-section');

    const inputProjectName = document.getElementById('id_project_name');
    const inputLifespan = document.getElementById('id_lifespan');
    const inputBudgetSource = document.getElementById('id_budget_source');
    const inputModelName = document.getElementById('id_model_name');
    const inputPropertyDetail = document.getElementById('id_property_detail');

    let debounceTimeout;

    function toHalfWidth(str) {
        if (!str) return '';
        // 將全形英數符號轉為半形，並去除所有空白字元
        return str.replace(/[\uFF01-\uFF5E]/g, function (char) {
            return String.fromCharCode(char.charCodeAt(0) - 0xfee0);
        }).replace(/\u3000/g, ' ').replace(/\s+/g, '');
    }

    function lookupAsset(deviceSn) {
        const cleanSn = toHalfWidth(deviceSn).trim();
        if (!cleanSn) {
            resetAssetInfo();
            return;
        }

        spinner.classList.remove('hidden');
        statusText.className = 'text-[10px] font-normal text-muted';
        statusText.textContent = '查詢中...';

        fetch(`/api/assets/${encodeURIComponent(cleanSn)}/`)
            .then(response => {
                if (response.status === 429) {
                    throw new Error('TOO_MANY_REQUESTS');
                }
                if (response.status === 403) {
                    throw new Error('FORBIDDEN_UNIT');
                }
                return response.json();
            })
            .then(data => {
                spinner.classList.add('hidden');
                if (data.found) {
                    statusText.className = 'text-[10px] font-normal text-green-400';
                    statusText.textContent = '已自動關聯資產';
                    if (inputProjectName) inputProjectName.value = data.project_name || '';
                    if (inputLifespan) inputLifespan.value = data.lifespan || '';
                    if (inputBudgetSource) inputBudgetSource.value = data.budget_source || '';
                    if (inputModelName) inputModelName.value = data.model_name || '';
                    if (inputPropertyDetail) inputPropertyDetail.value = data.property_detail || '';

                    const assetTitle = document.getElementById('asset-info-title');
                    if (assetTitle) {
                        assetTitle.innerHTML = '<i class="fa-solid fa-circle-check text-green-600"></i> 已自動查詢關聯資產資訊';
                    }
                    if (assetSection) assetSection.classList.remove('hidden');

                    if (data.category_id) {
                        if (categorySelectInstance) {
                            categorySelectInstance.setSelected(data.category_id);
                        } else {
                            categorySelect.value = data.category_id;
                        }
                    }
                } else {
                    statusText.className = 'text-[10px] font-normal text-amber-400';
                    statusText.textContent = data.message;
                    resetAssetInfo();
                }
            })
            .catch(error => {
                spinner.classList.add('hidden');
                statusText.className = 'text-[10px] font-normal text-red-400';
                if (error.message === 'TOO_MANY_REQUESTS') {
                    statusText.textContent = '查詢過於頻繁，請稍候再試';
                } else if (error.message === 'FORBIDDEN_UNIT') {
                    statusText.textContent = '此序號屬於其他學校，您無法報修';
                } else {
                    statusText.textContent = '連線失敗，請繼續填寫';
                }
                resetAssetInfo();
            });
    }

    function resetAssetInfo() {
        // 如果 device_sn 是空的，就把輸入框清空；否則不主動清空，保留供手動填寫
        if (!snInput.value.trim()) {
            if (inputProjectName) inputProjectName.value = '';
            if (inputLifespan) inputLifespan.value = '';
            if (inputBudgetSource) inputBudgetSource.value = '';
            if (inputModelName) inputModelName.value = '';
            if (inputPropertyDetail) inputPropertyDetail.value = '';
        }
    }

    // ==========================================
    // 現階段用不到才註解 不要隨手修改
    // ==========================================
    // snInput.addEventListener('input', function () {
    //     clearTimeout(debounceTimeout);
    //     // 輸入時自動將全形轉為半形並去除空白
    //     const currentCleanVal = toHalfWidth(snInput.value);
    //     if (snInput.value !== currentCleanVal) {
    //         snInput.value = currentCleanVal;
    //     }
    //     // 前台資產搜尋暫時停用，統一由使用者手動輸入
    //     /*
    //     debounceTimeout = setTimeout(() => {
    //         lookupAsset(snInput.value);
    //     }, 600);
    //     */
    // });
    // 
    // snInput.addEventListener('blur', function () {
    //     clearTimeout(debounceTimeout);
    //     // 離開焦點時做最終清理
    //     snInput.value = toHalfWidth(snInput.value);
    //     // 前台資產搜尋暫時停用，統一由使用者手動輸入
    //     /*
    //     lookupAsset(snInput.value);
    //     */
    // });
});

// Initialize Third-Party UI Plugins (Slim Select & Flatpickr) and Ajax events
document.addEventListener('DOMContentLoaded', function () {
    // 1. Initialize Flatpickr for date range input
    const dateRangeInput = document.getElementById('search_date_range');
    if (dateRangeInput) {
        try {
            flatpickr(dateRangeInput, {
                mode: "range",
                dateFormat: "Y-m-d",
                locale: "zh_tw",
                allowInput: true,
                onChange: function (selectedDates, dateStr, instance) {
                    if (isUpdatingForm) return;
                    if (selectedDates.length === 0) {
                        fetchRepairs(1, true);
                    }
                },
                onClose: function (selectedDates, dateStr, instance) {
                    if (isUpdatingForm) return;
                    fetchRepairs(1, true);
                }
            });
        } catch (e) {
            console.error("Flatpickr initialization failed:", e);
        }
    }

    // 2. Initialize Slim Select for top searches
    const searchCat = document.getElementById('search_category');
    if (searchCat) {
        try {
            searchCategorySelectInstance = new SlimSelect({
                select: searchCat,
                settings: {
                    showSearch: false,
                    placeholderText: '全部分類'
                },
                events: {
                    afterChange: function () {
                        if (isUpdatingForm) return;
                        fetchRepairs(1, true);
                    }
                }
            });
        } catch (e) {
            console.error("search_category SlimSelect initialization failed:", e);
        }
    }

    const searchStatus = document.getElementById('search_status');
    if (searchStatus) {
        try {
            searchStatusSelectInstance = new SlimSelect({
                select: searchStatus,
                settings: {
                    showSearch: false,
                    placeholderText: '全部狀態'
                },
                events: {
                    afterChange: function () {
                        if (isUpdatingForm) return;
                        fetchRepairs(1, true);
                    }
                }
            });
        } catch (e) {
            console.error("search_status SlimSelect initialization failed:", e);
        }
    }

    // 3. Initialize Slim Select for Modal category select
    const modalCat = document.getElementById('id_category');
    if (modalCat) {
        try {
            categorySelectInstance = new SlimSelect({
                select: modalCat,
                settings: {
                    showSearch: false,
                    placeholderText: '-- 請選擇報修類型 --'
                }
            });
        } catch (e) {
            console.error("modal category SlimSelect initialization failed:", e);
        }
    }

    // 4. Bind AJAX Form Submit (Allows search on Enter)
    const filterForm = document.getElementById('search-filter-form');
    if (filterForm) {
        filterForm.addEventListener('submit', function (e) {
            e.preventDefault();
            if (isUpdatingForm) return;
            fetchRepairs(1, true); // Search triggers back to page 1
        });
    }

    // 5. Bind AJAX input search with debounce for device SN or model name
    const searchQ = document.getElementById('search_q');
    if (searchQ) {
        searchQ.addEventListener('input', debounce(function () {
            if (isUpdatingForm) return;
            fetchRepairs(1, true);
        }, 500));
    }

    // 6. Bind AJAX Reset button
    const resetBtn = document.getElementById('btn-reset');
    if (resetBtn) {
        resetBtn.addEventListener('click', function () {
            isUpdatingForm = true;

            const searchQInput = document.getElementById('search_q');
            if (searchQInput) searchQInput.value = '';

            if (searchCategorySelectInstance) {
                try {
                    searchCategorySelectInstance.setSelected('');
                } catch (e) {
                    searchCategorySelectInstance.select.value = '';
                }
            }
            if (searchStatusSelectInstance) {
                try {
                    searchStatusSelectInstance.setSelected('');
                } catch (e) {
                    searchStatusSelectInstance.select.value = '';
                }
            }

            if (dateRangeInput && dateRangeInput._flatpickr) {
                dateRangeInput._flatpickr.clear();
            }

            isUpdatingForm = false;
            fetchRepairs(1, true);
        });
    }

    // 7. Handle browser popstate to allow back/forward navigation with AJAX
    window.addEventListener('popstate', function (e) {
        isUpdatingForm = true;
        syncFormFromUrl();
        isUpdatingForm = false;
        fetchRepairsFromUrl();
    });
});

// --- Skeleton Loader Helper Functions ---
let originalListHtml = '';

function showSkeleton() {
    const listContainer = document.getElementById('repairs-list-container');
    if (!listContainer) return;

    // 儲存原本的 HTML 以便在失敗時復原
    originalListHtml = listContainer.innerHTML;

    const tbody = listContainer.querySelector('tbody');
    if (tbody) {
        tbody.innerHTML = Array(5).fill(0).map(() => `
            <tr class="animate-pulse">
                <td class="px-6 py-5">
                    <div class="flex items-center gap-3">
                        <div class="h-6 bg-black/[0.04] rounded-md w-12"></div>
                        <div class="h-5 bg-black/[0.04] rounded w-28"></div>
                    </div>
                </td>
                <td class="px-6 py-5">
                    <div class="h-5 bg-black/[0.04] rounded w-20"></div>
                    <div class="h-4 bg-black/[0.04] rounded w-16 mt-2"></div>
                </td>
                <td class="px-6 py-5">
                    <div class="h-5 bg-black/[0.04] rounded w-24"></div>
                    <div class="h-4 bg-black/[0.04] rounded w-16 mt-2"></div>
                </td>
                <td class="px-6 py-5"><div class="h-5 bg-black/[0.04] rounded w-20"></div></td>
                <td class="px-6 py-5"><div class="h-6 bg-black/[0.04] rounded-full w-16 mx-auto"></div></td>
                <td class="px-6 py-5"><div class="h-8 bg-black/[0.04] rounded-full w-8 ml-auto"></div></td>
            </tr>
        `).join('');
    } else {
        listContainer.innerHTML = `
            <div class="bg-surface border border-black/5 rounded-[18px] overflow-hidden animate-pulse">
                <div class="p-6 border-b border-black/5 flex justify-between">
                    <div class="h-5 bg-black/[0.04] rounded w-1/4"></div>
                    <div class="h-5 bg-black/[0.04] rounded w-1/12"></div>
                </div>
                <div class="p-6 space-y-6">
                    ${Array(4).fill(0).map(() => `
                        <div class="flex justify-between items-center">
                            <div class="space-y-2 w-1/3">
                                <div class="h-5 bg-black/[0.04] rounded w-3/4"></div>
                                <div class="h-4 bg-black/[0.04] rounded w-1/2"></div>
                            </div>
                            <div class="h-5 bg-black/[0.04] rounded w-1/6"></div>
                            <div class="h-6 bg-black/[0.04] rounded-full w-16"></div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }
}

function restoreOriginalList() {
    const listContainer = document.getElementById('repairs-list-container');
    if (listContainer && originalListHtml) {
        listContainer.innerHTML = originalListHtml;
    }
}

// Ajax Fetch logic for filters
function fetchRepairs(page = 1, pushToHistory = true) {
    const form = document.getElementById('search-filter-form');
    if (!form) return;

    const formData = new FormData(form);
    const urlParams = new URLSearchParams();

    for (const [key, value] of formData.entries()) {
        const cleanVal = value.trim();
        if (cleanVal) {
            urlParams.set(key, cleanVal);
        }
    }

    if (page && page > 1) {
        urlParams.set('page', page);
    } else {
        urlParams.delete('page');
    }

    const queryString = urlParams.toString();
    const fetchUrl = queryString ? `?${queryString}` : window.location.pathname;

    const listContainer = document.getElementById('repairs-list-container');
    if (listContainer) {
        showSkeleton();
    }

    fetch(fetchUrl, {
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
        .then(response => {
            if (!response.ok) throw new Error('Query failed');
            return response.text();
        })
        .then(html => {
            if (listContainer) {
                listContainer.innerHTML = html;
            }

            if (pushToHistory) {
                const newUrl = queryString ? `${window.location.pathname}?${queryString}` : window.location.pathname;
                history.pushState(null, '', newUrl);
            }
        })
        .catch(error => {
            console.error('Ajax filter error:', error);
            restoreOriginalList();
        });
}

// Fetch repairs based on current URL parameters (for popstate)
function fetchRepairsFromUrl() {
    const listContainer = document.getElementById('repairs-list-container');
    if (listContainer) {
        showSkeleton();
    }

    const fetchUrl = window.location.search || window.location.pathname;

    fetch(fetchUrl, {
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
        .then(response => {
            if (!response.ok) throw new Error('Query failed');
            return response.text();
        })
        .then(html => {
            if (listContainer) {
                listContainer.innerHTML = html;
            }
        })
        .catch(error => {
            console.error('Ajax popstate load error:', error);
            restoreOriginalList();
        });
}

// Helper function to change page while preserving search filters
function changePage(pageNum) {
    fetchRepairs(pageNum, true);
}

// Sync form inputs with URL parameters
function syncFormFromUrl() {
    const urlParams = new URLSearchParams(window.location.search);

    const searchQ = document.getElementById('search_q');
    if (searchQ) searchQ.value = urlParams.get('q') || '';

    const category = urlParams.get('category') || '';
    if (searchCategorySelectInstance) {
        try {
            searchCategorySelectInstance.setSelected(category);
        } catch (e) {
            document.getElementById('search_category').value = category;
        }
    }

    const status = urlParams.get('status') || '';
    if (searchStatusSelectInstance) {
        try {
            searchStatusSelectInstance.setSelected(status);
        } catch (e) {
            document.getElementById('search_status').value = status;
        }
    }

    const dateRange = urlParams.get('date_range') || '';
    const dateRangeInput = document.getElementById('search_date_range');
    if (dateRangeInput) {
        dateRangeInput.value = dateRange;
        if (dateRangeInput._flatpickr) {
            try {
                if (dateRange) {
                    dateRangeInput._flatpickr.setDate(dateRange.split(' to '));
                } else {
                    dateRangeInput._flatpickr.clear();
                }
            } catch (e) {
                console.error("Flatpickr sync failed:", e);
            }
        }
    }
}

// --- Photo Upload helper functions ---
function triggerPhotoSelect() {
    for (let i = 1; i <= 3; i++) {
        const fileInput = document.getElementById(`input-file-${i}`);
        const previewCard = document.getElementById(`preview-card-${i}`);

        // Find the first hidden preview card to upload into
        if (previewCard && previewCard.classList.contains('hidden') && fileInput && (!fileInput.files || fileInput.files.length === 0)) {
            fileInput.click();
            break;
        }
    }
}

function handlePhotoSelected(index) {
    const fileInput = document.getElementById(`input-file-${index}`);
    const previewCard = document.getElementById(`preview-card-${index}`);
    const imgPreview = document.getElementById(`img-preview-${index}`);
    const deleteFlag = document.getElementById(`delete-flag-${index}`);

    if (fileInput && fileInput.files && fileInput.files[0]) {
        const file = fileInput.files[0];

        // 驗證副檔名/格式
        const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!allowedTypes.includes(file.type)) {
            Swal.fire({
                toast: true,
                position: 'bottom-end',
                icon: 'warning',
                title: '只允許上傳 JPG, PNG, GIF, WEBP 圖片格式',
                showConfirmButton: false,
                timer: 3000,
                timerProgressBar: true
            });
            fileInput.value = '';
            return;
        }

        if (file.size > 5 * 1024 * 1024) {
            Swal.fire({
                toast: true,
                position: 'bottom-end',
                icon: 'warning',
                title: '照片大小不可超過 5MB',
                showConfirmButton: false,
                timer: 3000,
                timerProgressBar: true
            });
            fileInput.value = '';
            return;
        }

        const objectUrl = URL.createObjectURL(file);
        if (imgPreview) imgPreview.src = objectUrl;
        if (previewCard) previewCard.classList.remove('hidden');
        if (deleteFlag) deleteFlag.value = 'false';

        updateUploadTriggerVisibility();
    }
}

function removeSelectedPhoto(index) {
    const fileInput = document.getElementById(`input-file-${index}`);
    const previewCard = document.getElementById(`preview-card-${index}`);
    const imgPreview = document.getElementById(`img-preview-${index}`);
    const deleteFlag = document.getElementById(`delete-flag-${index}`);

    if (fileInput) fileInput.value = '';
    if (imgPreview) imgPreview.src = '';
    if (previewCard) previewCard.classList.add('hidden');
    if (deleteFlag) deleteFlag.value = 'true';

    updateUploadTriggerVisibility();
}

function updateUploadTriggerVisibility() {
    const triggerCard = document.getElementById('upload-trigger-card');
    if (!triggerCard) return;

    let visiblePreviewsCount = 0;
    for (let i = 1; i <= 3; i++) {
        const previewCard = document.getElementById(`preview-card-${i}`);
        if (previewCard && !previewCard.classList.contains('hidden')) {
            visiblePreviewsCount++;
        }
    }

    if (visiblePreviewsCount >= 3) {
        triggerCard.style.display = 'none';
    } else {
        triggerCard.style.display = 'flex';
    }
}

function resetPhotoUploader() {
    for (let i = 1; i <= 3; i++) {
        removeSelectedPhoto(i);
        const deleteFlag = document.getElementById(`delete-flag-${i}`);
        if (deleteFlag) deleteFlag.value = 'false';
    }
}
